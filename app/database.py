"""Database configuration and setup."""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base

from app.config import settings

# SQLAlchemy Base
Base = declarative_base()

# Async engine
engine = create_async_engine(
    settings.database_url,
    echo=not settings.is_production,
    future=True,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncSession:
    """
    Dependency for getting async database session.
    
    Yields:
        AsyncSession instance
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Initialize database tables."""
    # Import all models here (NOT at top-level) to avoid circular imports.
    # Models import Base from this module, so importing them at the top
    # would create a circular dependency.
    import app.models.session  # noqa: F401
    import app.models.product  # noqa: F401
    import app.models.order  # noqa: F401
    import app.models.conversation_message  # noqa: F401
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

