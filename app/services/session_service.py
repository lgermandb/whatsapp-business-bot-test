"""Session management service."""

from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import Session
from app.conversation.states import ConversationState
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class SessionService:
    """Service for managing user conversation sessions."""
    
    @staticmethod
    async def get_or_create_session(
        db: AsyncSession,
        phone_number: str
    ) -> Session:
        """
        Get existing session or create a new one.
        
        Args:
            db: Database session
            phone_number: User's phone number
            
        Returns:
            Session object
        """
        try:
            # Try to get existing session
            result = await db.execute(
                select(Session).where(Session.phone_number == phone_number)
            )
            session = result.scalar_one_or_none()
            
            if session:
                # Update activity timestamp
                session.update_activity()
                await db.commit()
                await db.refresh(session)
                logger.info(f"Retrieved existing session for {phone_number}")
            else:
                # Create new session
                session = Session(
                    phone_number=phone_number,
                    current_state=ConversationState.START,
                    context_json="{}"
                )
                db.add(session)
                await db.commit()
                await db.refresh(session)
                logger.info(f"Created new session for {phone_number}")
            
            return session
            
        except Exception as e:
            logger.error(f"Error getting/creating session for {phone_number}: {e}")
            await db.rollback()
            raise
    
    @staticmethod
    async def update_state(
        db: AsyncSession,
        session: Session,
        new_state: ConversationState
    ) -> Session:
        """
        Update session state.
        
        Args:
            db: Database session
            session: Session object
            new_state: New conversation state
            
        Returns:
            Updated session
        """
        try:
            session.current_state = new_state.value
            session.update_activity()
            await db.commit()
            await db.refresh(session)
            logger.info(f"Updated session {session.id} state to {new_state}")
            return session
        except Exception as e:
            logger.error(f"Error updating session state: {e}")
            await db.rollback()
            raise
    
    @staticmethod
    async def update_context(
        db: AsyncSession,
        session: Session,
        context_updates: Dict[str, Any]
    ) -> Session:
        """
        Update session context data.
        
        Args:
            db: Database session
            session: Session object
            context_updates: Dictionary of context updates
            
        Returns:
            Updated session
        """
        try:
            # Merge updates with existing context
            current_context = session.context
            current_context.update(context_updates)
            session.context = current_context
            session.update_activity()
            
            await db.commit()
            await db.refresh(session)
            logger.debug(f"Updated context for session {session.id}")
            return session
        except Exception as e:
            logger.error(f"Error updating session context: {e}")
            await db.rollback()
            raise
    
    @staticmethod
    async def clear_context(
        db: AsyncSession,
        session: Session,
        keys: Optional[list] = None
    ) -> Session:
        """
        Clear specific keys or entire session context.
        
        Args:
            db: Database session
            session: Session object
            keys: Optional list of keys to clear (if None, clears all)
            
        Returns:
            Updated session
        """
        try:
            if keys is None:
                # Clear entire context
                session.context = {}
            else:
                # Clear specific keys
                current_context = session.context
                for key in keys:
                    current_context.pop(key, None)
                session.context = current_context
            
            session.update_activity()
            await db.commit()
            await db.refresh(session)
            logger.debug(f"Cleared context for session {session.id}")
            return session
        except Exception as e:
            logger.error(f"Error clearing session context: {e}")
            await db.rollback()
            raise
    
    @staticmethod
    async def reset_session(
        db: AsyncSession,
        session: Session
    ) -> Session:
        """
        Reset session to initial state.
        
        Args:
            db: Database session
            session: Session object
            
        Returns:
            Reset session
        """
        try:
            session.current_state = ConversationState.START
            session.context = {}
            session.update_activity()
            
            await db.commit()
            await db.refresh(session)
            logger.info(f"Reset session {session.id}")
            return session
        except Exception as e:
            logger.error(f"Error resetting session: {e}")
            await db.rollback()
            raise
    
    @staticmethod
    async def cleanup_expired_sessions(
        db: AsyncSession,
        hours: int = 24
    ) -> int:
        """
        Delete sessions older than specified hours.
        
        Args:
            db: Database session
            hours: Number of hours before expiration
            
        Returns:
            Number of deleted sessions
        """
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            result = await db.execute(
                delete(Session).where(Session.last_activity < cutoff_time)
            )
            await db.commit()
            deleted_count = result.rowcount
            logger.info(f"Cleaned up {deleted_count} expired sessions")
            return deleted_count
        except Exception as e:
            logger.error(f"Error cleaning up sessions: {e}")
            await db.rollback()
            return 0
