"""State management for conversations."""

from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import Session
from app.conversation.states import ConversationState
from app.services.session_service import SessionService
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class StateManager:
    """Manages conversation state transitions and context."""
    
    @staticmethod
    async def get_session(db: AsyncSession, phone_number: str) -> Session:
        """
        Get or create user session.
        
        Args:
            db: Database session
            phone_number: User phone number
            
        Returns:
            Session object
        """
        return await SessionService.get_or_create_session(db, phone_number)
    
    @staticmethod
    async def transition_to(
        db: AsyncSession,
        session: Session,
        new_state: ConversationState,
        context_updates: Dict[str, Any] = None
    ) -> Session:
        """
        Transition to new state with optional context updates.
        
        Args:
            db: Database session
            session: Current session
            new_state: Target state
            context_updates: Optional context updates
            
        Returns:
            Updated session
        """
        logger.info(
            f"State transition for {session.phone_number}: "
            f"{session.current_state} -> {new_state.value}"
        )
        
        # Update state
        session = await SessionService.update_state(db, session, new_state)
        
        # Update context if provided
        if context_updates:
            session = await SessionService.update_context(db, session, context_updates)
        
        return session
    
    @staticmethod
    async def update_context(
        db: AsyncSession,
        session: Session,
        updates: Dict[str, Any]
    ) -> Session:
        """
        Update session context.
        
        Args:
            db: Database session
            session: Current session
            updates: Context updates
            
        Returns:
            Updated session
        """
        return await SessionService.update_context(db, session, updates)
    
    @staticmethod
    async def clear_cart(db: AsyncSession, session: Session) -> Session:
        """
        Clear cart from session context.
        
        Args:
            db: Database session
            session: Current session
            
        Returns:
            Updated session
        """
        return await SessionService.clear_context(db, session, ["cart"])
    
    @staticmethod
    async def reset(db: AsyncSession, session: Session) -> Session:
        """
        Reset session to initial state.
        
        Args:
            db: Database session
            session: Current session
            
        Returns:
            Reset session
        """
        return await SessionService.reset_session(db, session)
    
    @staticmethod
    def get_current_state(session: Session) -> ConversationState:
        """
        Get current conversation state.
        
        Args:
            session: Session object
            
        Returns:
            Current ConversationState
        """
        try:
            return ConversationState(session.current_state)
        except ValueError:
            logger.warning(f"Invalid state: {session.current_state}, resetting to START")
            return ConversationState.START
    
    @staticmethod
    def get_context_value(session: Session, key: str, default: Any = None) -> Any:
        """
        Get value from session context.
        
        Args:
            session: Session object
            key: Context key
            default: Default value if key not found
            
        Returns:
            Context value or default
        """
        return session.context.get(key, default)
    
    @staticmethod
    def get_cart(session: Session) -> Dict[str, Any]:
        """
        Get cart from session context.
        
        Args:
            session: Session object
            
        Returns:
            Cart dictionary
        """
        return session.context.get("cart", {"items": []})
    
    @staticmethod
    def get_history(session: Session) -> list:
        """
        Get conversation history from session context.
        
        Args:
            session: Session object
            
        Returns:
            List of message dicts [{"role": "user"/"assistant", "text": "..."}]
        """
        return session.context.get("conversation_history", [])
    
    @staticmethod
    async def append_to_history(
        db: AsyncSession,
        session: Session,
        role: str,
        text: str,
        max_messages: int = 20
    ) -> Session:
        """
        Append a message to conversation history.
        
        Args:
            db: Database session
            session: Session object
            role: "user" or "assistant"
            text: Message text
            max_messages: Max messages to keep in history
            
        Returns:
            Updated session
        """
        history = session.context.get("conversation_history", [])
        history.append({"role": role, "text": text})
        
        # Trim to max length
        if len(history) > max_messages:
            history = history[-max_messages:]
        
        return await StateManager.update_context(
            db, session, {"conversation_history": history}
        )
