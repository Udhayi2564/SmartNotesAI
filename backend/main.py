from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import json
from datetime import datetime
from database import init_db, get_db_connection
from schemas import NoteCreate, NoteResponse, InsightsResponse
from ai_engine import AIEngine

app = FastAPI(title="SmartNotes AI API")

# Configure CORS for both mobile and web
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8081",      # Expo web dev server
        "http://127.0.0.1:8081",
        "http://localhost:19006",     # Alternative Expo web port
        "*"                            # Allow all for development (restrict in production)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ai_engine = AIEngine()

@app.on_event("startup")
def startup_event():
    init_db()

@app.get("/")
def root():
    return {"message": "SmartNotes AI API", "status": "running"}

@app.post("/notes", response_model=NoteResponse)
def create_note(note: NoteCreate):
    try:
        ai_results = ai_engine.process_note(note.title, note.content)
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO notes (title, content, tags, summary, key_points, reading_time)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            note.title,
            note.content,
            json.dumps(ai_results["tags"]),
            ai_results["summary"],
            json.dumps(ai_results["key_points"]),
            ai_results["reading_time"]
        ))
        
        conn.commit()
        note_id = cursor.lastrowid
        
        cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        row = cursor.fetchone()
        conn.close()
        
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "tags": json.loads(row["tags"]),
            "summary": row["summary"],
            "key_points": json.loads(row["key_points"]),
            "reading_time": row["reading_time"],
            "created_at": row["created_at"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating note: {str(e)}")

@app.get("/notes", response_model=List[NoteResponse])
def get_notes():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM notes ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        
        notes = []
        for row in rows:
            notes.append({
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "tags": json.loads(row["tags"]),
                "summary": row["summary"],
                "key_points": json.loads(row["key_points"]),
                "reading_time": row["reading_time"],
                "created_at": row["created_at"]
            })
        
        return notes
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching notes: {str(e)}")

@app.get("/notes/{note_id}", response_model=NoteResponse)
def get_note(note_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            raise HTTPException(status_code=404, detail="Note not found")
        
        return {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "tags": json.loads(row["tags"]),
            "summary": row["summary"],
            "key_points": json.loads(row["key_points"]),
            "reading_time": row["reading_time"],
            "created_at": row["created_at"]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching note: {str(e)}")

@app.delete("/notes/{note_id}")
def delete_note(note_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        if not cursor.fetchone():
            conn.close()
            raise HTTPException(status_code=404, detail="Note not found")
        
        cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        conn.commit()
        conn.close()
        
        return {"message": "Note deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting note: {str(e)}")

@app.get("/notes/search/query")
def search_notes(q: str = ""):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = f"%{q}%"
        cursor.execute("""
            SELECT * FROM notes 
            WHERE title LIKE ? OR content LIKE ? OR tags LIKE ?
            ORDER BY created_at DESC
        """, (query, query, query))
        
        rows = cursor.fetchall()
        conn.close()
        
        notes = []
        for row in rows:
            notes.append({
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "tags": json.loads(row["tags"]),
                "summary": row["summary"],
                "key_points": json.loads(row["key_points"]),
                "reading_time": row["reading_time"],
                "created_at": row["created_at"]
            })
        
        return notes
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching notes: {str(e)}")

@app.get("/notes/insights/stats", response_model=InsightsResponse)
def get_insights():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Total notes count
        cursor.execute("SELECT COUNT(*) as count FROM notes")
        total_notes = cursor.fetchone()["count"]
        
        # Get all tags
        cursor.execute("SELECT tags FROM notes")
        all_tags = []
        for row in cursor.fetchall():
            all_tags.extend(json.loads(row["tags"]))
        
        # Count tag occurrences
        tag_counts = {}
        for tag in all_tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        # Get top 5 most used tags
        most_used_tags = [{"tag": tag, "count": count} for tag, count in 
                          sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]]
        
        # Average reading time
        cursor.execute("SELECT AVG(reading_time) as avg_time FROM notes")
        avg_time = cursor.fetchone()["avg_time"] or 0
        
        # Notes created today
        today = datetime.now().date()
        cursor.execute("SELECT COUNT(*) as count FROM notes WHERE DATE(created_at) = ?", (today,))
        notes_today = cursor.fetchone()["count"]
        
        conn.close()
        
        return {
            "total_notes": total_notes,
            "most_used_tags": most_used_tags,
            "average_reading_time": round(avg_time, 1),
            "notes_today": notes_today
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching insights: {str(e)}")

@app.delete("/notes/clear")
def clear_all_notes():
    """Delete all notes from database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get count before deleting
        cursor.execute("SELECT COUNT(*) as count FROM notes")
        deleted_count = cursor.fetchone()["count"]
        
        # Delete all notes
        cursor.execute("DELETE FROM notes")
        conn.commit()
        conn.close()
        
        return {
            "message": "All notes deleted successfully", 
            "deleted_count": deleted_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing notes: {str(e)}")
