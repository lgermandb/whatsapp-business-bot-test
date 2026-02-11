"""Intent recognition and pattern matching."""

import re
from typing import Optional
from app.conversation.states import ConversationState
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class IntentHandler:
    """Handles intent recognition from user messages."""
    
    # Intent patterns (keyword matching)
    INTENT_PATTERNS = {
        "greeting": [
            r"\b(hi|hello|hey|howdy|greetings|good morning|good afternoon|good evening)\b",
        ],
        "browse": [
            r"\b(browse|show|view|see|list|catalog)\b.*\b(products|items|catalog)\b",
            r"\b(what|show me).*\b(available|have|sell)\b",
            r"^browse$",
            r"^catalog$",
        ],
        "search": [
            r"\b(search|find|look|looking for|need|want)\b.*\b(phone|laptop|tablet|watch|headphone)\b",
            r"^(phone|laptop|tablet|watch|headphone|computer)",
        ],
        "cart": [
            r"\b(cart|basket)\b",
            r"\b(my cart|view cart|show cart|check cart)\b",
            r"^cart$",
        ],
        "checkout": [
            r"\b(checkout|buy|purchase|order|pay)\b",
            r"\b(proceed to checkout)\b",
        ],
        "help": [
            r"\b(help|assist|support|what can you do|how does this work)\b",
            r"^\?$",
            r"^help$",
        ],
        "cancel": [
            r"\b(cancel|stop|quit|exit|nevermind|abort)\b",
            r"^cancel$",
        ],
        "back": [
            r"\b(back|return|go back|previous)\b",
            r"^back$",
        ],
        "start_over": [
            r"\b(start over|restart|begin again|reset)\b",
        ],
    }
    
    @classmethod
    def recognize_intent(cls, message_text: str) -> Optional[str]:
        """
        Recognize user intent from message text.
        
        Args:
            message_text: User's message text
            
        Returns:
            Intent name or None
        """
        if not message_text:
            return None
        
        # Normalize message
        text = message_text.lower().strip()
        
        # Check each intent pattern
        for intent, patterns in cls.INTENT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    logger.debug(f"Recognized intent '{intent}' from: {message_text}")
                    return intent
        
        logger.debug(f"No intent recognized from: {message_text}")
        return None
    
    @classmethod
    def should_transition_to_main_menu(cls, message_text: str) -> bool:
        """
        Check if message should trigger return to main menu.
        
        Args:
            message_text: User's message
            
        Returns:
            True if should go to main menu
        """
        intent = cls.recognize_intent(message_text)
        return intent in ["back", "start_over", "cancel"]
    
    @classmethod
    def extract_search_query(cls, message_text: str) -> Optional[str]:
        """
        Extract search query from message.
        
        Args:
            message_text: User's message
            
        Returns:
            Search query or None
        """
        # Look for common search patterns
        patterns = [
            r"(?:search|find|looking for|need|want)\s+(.+)",
            r"^(.+?)(?:\s+please)?$",  # Fallback: use whole message
        ]
        
        text = message_text.strip()
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                query = match.group(1).strip()
                if len(query) > 2:  # Minimum query length
                    return query
        
        return None
    
    @classmethod
    def is_affirmative(cls, message_text: str) -> bool:
        """
        Check if message is affirmative (yes/confirm).
        
        Args:
            message_text: User's message
            
        Returns:
            True if affirmative
        """
        affirmatives = [
            r"^yes$",
            r"^yeah$",
            r"^yep$",
            r"^sure$",
            r"^ok$",
            r"^okay$",
            r"^confirm$",
            r"^correct$",
            r"^right$",
            r"^👍$",
            r"^✓$",
            r"^✅$",
        ]
        
        text = message_text.lower().strip()
        return any(re.match(pattern, text) for pattern in affirmatives)
    
    @classmethod
    def is_negative(cls, message_text: str) -> bool:
        """
        Check if message is negative (no/cancel).
        
        Args:
            message_text: User's message
            
        Returns:
            True if negative
        """
        negatives = [
            r"^no$",
            r"^nope$",
            r"^nah$",
            r"^cancel$",
            r"^stop$",
            r"^wrong$",
            r"^incorrect$",
            r"^👎$",
            r"^❌$",
        ]
        
        text = message_text.lower().strip()
        return any(re.match(pattern, text) for pattern in negatives)
