from sqlmodel import SQLModel, create_engine, Session
from pathlib import Path
from contextlib import contextmanager
from .config import get_config
from .storage.models import Thought, AIInteraction  # Import models to ensure they're registered

def get_engine():
    """Get database engine with current configuration"""
    config = get_config()
    return create_engine(
        config.database.url,
        echo=config.database.echo,
        connect_args={"timeout": config.database.connect_timeout} if "sqlite" in config.database.url else {},
        pool_size=config.database.pool_size if "sqlite" not in config.database.url else 5,
        max_overflow=config.database.max_overflow if "sqlite" not in config.database.url else 10
    )

def init_db():
    """Initialize database with current configuration"""
    engine = get_engine()
    SQLModel.metadata.create_all(engine)

@contextmanager
def get_db_session():
    """
    Provides a transactional database session.
    Ensures commit on success, rollback on error, and session close.
    """
    engine = get_engine()
    session = Session(engine)
    try:
        yield session
        session.commit()
    except Exception:
        # On any exception, rollback the transaction
        session.rollback()
        raise  # Re-raise the exception
    finally:
        # Always close the session
        session.close()

# Backward compatibility - can be removed after refactoring is complete
def get_session():
    """DEPRECATED: Use get_db_session() instead"""
    engine = get_engine()
    with Session(engine) as session:
        yield session
