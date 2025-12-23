import yake
import nltk
from collections import Counter
import re

try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
except:
    pass

class AIEngine:
    def __init__(self):
        self.kw_extractor = yake.KeywordExtractor(
            lan="en",
            n=1,
            dedupLim=0.9,
            top=10,
            features=None
        )
    
    def extract_tags(self, text: str, max_tags: int = 5) -> list:
        keywords = self.kw_extractor.extract_keywords(text)
        tags = [kw[0].lower() for kw in keywords[:max_tags]]
        return tags
    
    def generate_summary(self, text: str, max_length: int = 100) -> str:
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return text[:max_length]
        
        first_sentence = sentences[0]
        if len(first_sentence) > max_length:
            return first_sentence[:max_length] + "..."
        
        summary = first_sentence
        for sentence in sentences[1:]:
            if len(summary) + len(sentence) + 2 <= max_length:
                summary += ". " + sentence
            else:
                break
        
        return summary + "..."
    
    def extract_key_points(self, text: str, max_points: int = 3) -> list:
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 20]
        
        if not sentences:
            return [text[:50]]
        
        word_freq = Counter()
        for sentence in sentences:
            words = re.findall(r'\b[a-z]{4,}\b', sentence.lower())
            word_freq.update(words)
        
        sentence_scores = []
        for sentence in sentences:
            words = re.findall(r'\b[a-z]{4,}\b', sentence.lower())
            score = sum(word_freq[word] for word in words)
            sentence_scores.append((score, sentence))
        
        sentence_scores.sort(reverse=True)
        key_points = [sent for _, sent in sentence_scores[:max_points]]
        
        return key_points if key_points else [sentences[0]]
    
    def calculate_reading_time(self, text: str) -> int:
        words = len(text.split())
        reading_time = max(1, round(words / 200))
        return reading_time
    
    def process_note(self, title: str, content: str) -> dict:
        combined_text = f"{title}. {content}"
        
        return {
            "tags": self.extract_tags(combined_text),
            "summary": self.generate_summary(content),
            "key_points": self.extract_key_points(content),
            "reading_time": self.calculate_reading_time(content)
        }
