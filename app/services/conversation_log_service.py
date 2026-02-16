"""Service for logging conversation messages to the database."""

import json
from typing import Optional, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation_message import ConversationMessage
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class ConversationLogService:
    """Service for persisting conversation logs."""
    
    @staticmethod
    async def log_user_message(
        db: AsyncSession,
        phone_number: str,
        input_type: str,
        text: str,
        stt_provider: Optional[str] = None,
        stt_confidence: Optional[float] = None,
        stt_language: Optional[str] = None,
        audio_duration: Optional[float] = None,
        transcribed_text: Optional[str] = None,
    ) -> ConversationMessage:
        """
        Log an incoming user message.
        
        Args:
            phone_number: User's phone number
            input_type: "text", "audio", "button", or "list"
            text: The final text content (transcribed if audio)
            stt_provider: STT provider used (audio only)
            stt_confidence: Transcription confidence (audio only)
            stt_language: Detected language (audio only)
            audio_duration: Audio duration in seconds (audio only)
            transcribed_text: Transcribed text from STT (audio only)
        
        Returns:
            Created ConversationMessage record
        """
        try:
            msg = ConversationMessage(
                phone_number=phone_number,
                role="user",
                input_type=input_type,
                original_text=text,
                transcribed_text=transcribed_text,
                stt_provider=stt_provider,
                stt_confidence=stt_confidence,
                stt_language=stt_language,
                audio_duration=audio_duration,
            )
            db.add(msg)
            await db.commit()
            await db.refresh(msg)
            logger.debug(f"Logged user message #{msg.id} ({input_type}) from {phone_number}")
            return msg
        except Exception as e:
            logger.error(f"Error logging user message: {e}")
            await db.rollback()
            return None

    @staticmethod
    async def log_bot_response(
        db: AsyncSession,
        phone_number: str,
        response_text: str,
        ai_action: str = "none",
        ai_action_data: dict = None,
    ) -> ConversationMessage:
        """
        Log an outgoing bot response.
        
        Args:
            phone_number: User's phone number
            response_text: The bot's response text
            ai_action: The AI action executed
            ai_action_data: Action data dictionary
        
        Returns:
            Created ConversationMessage record
        """
        try:
            msg = ConversationMessage(
                phone_number=phone_number,
                role="assistant",
                response_text=response_text,
                ai_action=ai_action,
                ai_action_data=json.dumps(ai_action_data or {}),
            )
            db.add(msg)
            await db.commit()
            await db.refresh(msg)
            logger.debug(f"Logged bot response #{msg.id} (action={ai_action}) to {phone_number}")
            return msg
        except Exception as e:
            logger.error(f"Error logging bot response: {e}")
            await db.rollback()
            return None

    @staticmethod
    async def get_conversation_history(
        db: AsyncSession,
        phone_number: str,
        limit: int = 50,
    ) -> List[ConversationMessage]:
        """
        Get conversation history for a phone number, most recent first.
        
        Args:
            phone_number: User's phone number
            limit: Maximum number of messages to return
        
        Returns:
            List of ConversationMessage records
        """
        try:
            result = await db.execute(
                select(ConversationMessage)
                .where(ConversationMessage.phone_number == phone_number)
                .order_by(ConversationMessage.created_at.desc())
                .limit(limit)
            )
            messages = result.scalars().all()
            return list(reversed(messages))  # Return chronological order
        except Exception as e:
            logger.error(f"Error retrieving conversation history: {e}")
            return []
