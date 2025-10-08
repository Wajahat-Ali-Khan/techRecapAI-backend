from transformers import pipeline
import torch
from typing import List, Dict
import re

class SummarizationService:
    def __init__(self):
        self.device = 0 if torch.cuda.is_available() else -1
        self.summarizer = None
        self.initialized = False
    
    def initialize(self):
        """Initialize summarization model lazily"""
        if not self.initialized:
            print("🔄 Loading summarization model...")
            self.summarizer = pipeline(
                "summarization",
                model="facebook/bart-large-cnn",
                device=self.device
            )
            self.initialized = True
            print("✅ Summarization model loaded")
    
    async def summarize_text(self, text: str, max_length: int = 200) -> str:
        """Generate summary of text"""
        self.initialize()
        
        if len(text) < 100:
            return text
        
        try:
            # Split long text into chunks if needed
            max_chunk_length = 1024
            chunks = self._split_text(text, max_chunk_length)
            
            summaries = []
            for chunk in chunks:
                result = self.summarizer(
                    chunk,
                    max_length=max_length,
                    min_length=50,
                    do_sample=False
                )
                summaries.append(result[0]['summary_text'])
            
            # Combine summaries
            final_summary = " ".join(summaries)
            return final_summary
        except Exception as e:
            raise Exception(f"Summarization failed: {str(e)}")
    
    async def extract_action_items(self, text: str) -> List[str]:
        """Extract action items from text"""
        action_keywords = [
            r"need to\s+(\w+)",
            r"should\s+(\w+)",
            r"will\s+(\w+)",
            r"must\s+(\w+)",
            r"action item[s]?:?\s*(.+?)(?=\.|$)",
            r"todo[s]?:?\s*(.+?)(?=\.|$)",
            r"task[s]?:?\s*(.+?)(?=\.|$)",
            r"follow[- ]up:?\s*(.+?)(?=\.|$)",
        ]
        
        action_items = []
        sentences = re.split(r'[.!?]\s+', text)
        
        for sentence in sentences:
            for pattern in action_keywords:
                if re.search(pattern, sentence, re.IGNORECASE):
                    cleaned = sentence.strip()
                    if cleaned and len(cleaned) > 10:
                        action_items.append(cleaned)
                    break
        
        # Remove duplicates while preserving order
        seen = set()
        unique_actions = []
        for item in action_items:
            if item.lower() not in seen:
                seen.add(item.lower())
                unique_actions.append(item)
        
        return unique_actions[:10]  # Limit to 10 items
    
    async def extract_decisions(self, text: str) -> List[str]:
        """Extract decisions from text"""
        decision_keywords = [
            r"decided to\s+(.+?)(?=\.|$)",
            r"decision[s]?:?\s*(.+?)(?=\.|$)",
            r"agreed to\s+(.+?)(?=\.|$)",
            r"approved\s+(.+?)(?=\.|$)",
            r"concluded that\s+(.+?)(?=\.|$)",
            r"determined that\s+(.+?)(?=\.|$)",
        ]
        
        decisions = []
        sentences = re.split(r'[.!?]\s+', text)
        
        for sentence in sentences:
            for pattern in decision_keywords:
                match = re.search(pattern, sentence, re.IGNORECASE)
                if match:
                    cleaned = sentence.strip()
                    if cleaned and len(cleaned) > 10:
                        decisions.append(cleaned)
                    break
        
        # Remove duplicates
        seen = set()
        unique_decisions = []
        for item in decisions:
            if item.lower() not in seen:
                seen.add(item.lower())
                unique_decisions.append(item)
        
        return unique_decisions[:10]
    
    async def extract_topics(self, text: str) -> List[str]:
        """Extract main topics/keywords from text"""
        # Simple keyword extraction based on frequency
        words = re.findall(r'\b[A-Z][a-z]{3,}\b', text)
        
        # Count frequency
        word_freq = {}
        for word in words:
            word_lower = word.lower()
            if word_lower not in ['this', 'that', 'there', 'their', 'would', 'could', 'should']:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Get top topics
        sorted_topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        topics = [word for word, count in sorted_topics[:8] if count > 1]
        
        return topics
    
    def _split_text(self, text: str, max_length: int) -> List[str]:
        """Split text into chunks"""
        sentences = re.split(r'(?<=[.!?])\s+', text)
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) < max_length:
                current_chunk += sentence + " "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + " "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks

summarization_service = SummarizationService()