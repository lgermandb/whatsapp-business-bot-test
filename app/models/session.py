"""Session model for conversation state management."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
import json

from app.database import Base


class Session(Base):
    """User session model for tracking conversation state."""
    
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String(20), unique=True, index=True, nullable=False)
    current_state = Column(String(50), default="start")
    context_json = Column(Text, default="{}")  # JSON string for context data
    last_activity = Column(DateTime, default=datetime.utcnow, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    @property
    def context(self) -> dict:
        """Get session context as dictionary."""
        try:
            return json.loads(self.context_json)
        except:
            return {}
    
    @context.setter
    def context(self, value: dict):
        """Set session context from dictionary."""
        self.context_json = json.dumps(value)
    
    def update_activity(self):
        """Update last activity timestamp."""
        self.last_activity = datetime.utcnow()
    
    def to_dict(self):
        """Convert session to dictionary."""
        return {
            "id": self.id,
            "phone_number": self.phone_number,
            "current_state": self.current_state,
            "context": self.context,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None,
        }
