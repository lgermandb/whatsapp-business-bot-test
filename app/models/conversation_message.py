"""Conversation message model for logging all interactions."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime

from app.database import Base


class ConversationMessage(Base):
    """Persistent log of every message in a conversation.
    
    Stores both user messages and bot responses with full metadata
    including input type, STT results, and AI actions.
    """
    
    __tablename__ = "conversation_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String(20), index=True, nullable=False)
    role = Column(String(10), nullable=False)           # "user" | "assistant"
    input_type = Column(String(20), nullable=True)      # "text" | "audio" | "button" | "list"
    
    # Message content
    original_text = Column(Text, nullable=True)         # Raw text/button ID/list ID
    transcribed_text = Column(Text, nullable=True)      # STT result (audio only)
    
    # STT metadata (audio messages only)
    stt_provider = Column(String(30), nullable=True)    # "deepgram" | "groq_whisper"
    stt_confidence = Column(Float, nullable=True)
    stt_language = Column(String(10), nullable=True)
    audio_duration = Column(Float, nullable=True)       # seconds
    
    # AI response metadata (bot messages only)
    ai_action = Column(String(50), nullable=True)       # "show_products", "none", etc.
    ai_action_data = Column(Text, nullable=True)        # JSON string
    response_text = Column(Text, nullable=True)         # Bot's response
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "phone_number": self.phone_number,
            "role": self.role,
            "input_type": self.input_type,
            "original_text": self.original_text,
            "transcribed_text": self.transcribed_text,
            "stt_provider": self.stt_provider,
            "stt_confidence": self.stt_confidence,
            "stt_language": self.stt_language,
            "audio_duration": self.audio_duration,
            "ai_action": self.ai_action,
            "ai_action_data": self.ai_action_data,
            "response_text": self.response_text,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
