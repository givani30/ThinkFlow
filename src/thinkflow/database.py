from sqlmodel import SQLModel, create_engine, Session
from pathlib import Path
from .config import get_config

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
   
def get_session():
    """Get database session with current configuration"""
    engine = get_engine()
    with Session(engine) as session:
        yield session
