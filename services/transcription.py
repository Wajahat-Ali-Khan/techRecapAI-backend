
import whisper
import torch
from typing import Optional
import os
import sys

def ensure_numpy_installed():
    try:
        import numpy  # noqa: F401
    except Exception as exc:
        raise RuntimeError(
            f"Transcription dependency missing: numpy not importable in interpreter {sys.executable}. "
            f"Error: {exc}. Install with: {sys.executable} -m pip install numpy"
        )

class TranscriptionService:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = None
        self.model_name = "base"  # Options: tiny, base, small, medium, large
        
    def load_model(self):
        """Load Whisper model lazily"""
        if self.model is None:
            print(f"🔄 Loading Whisper {self.model_name} model on {self.device}...")
            self.model = whisper.load_model(self.model_name, device=self.device)
            print("✅ Whisper model loaded")
    
    async def transcribe_audio(self, audio_path: str) -> dict:
        """Transcribe audio file using Whisper"""
        ensure_numpy_installed()
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        self.load_model()
        
        try:
            # Transcribe with Whisper
            result = self.model.transcribe(
                audio_path,
                language="en",
                task="transcribe",
                fp16=False if self.device == "cpu" else True
            )
            
            return {
                "text": result["text"].strip(),
                "language": result.get("language", "en"),
                "segments": result.get("segments", [])
            }
        except Exception as e:
            raise Exception(f"Transcription failed: {str(e)}")
    
    def get_audio_duration(self, audio_path: str) -> float:
        """Get audio duration in seconds"""
        try:
            import librosa
            duration = librosa.get_duration(path=audio_path)
            return round(duration, 2)
        except:
            # Fallback: use whisper's audio loader
            import whisper.audio as audio_utils
            audio = audio_utils.load_audio(audio_path)
            return round(len(audio) / 16000, 2)  # Whisper uses 16kHz sample rate

transcription_service = TranscriptionService()