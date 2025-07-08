"""
Shared fixtures for storage tests.
"""

import pytest
from sqlmodel import SQLModel, create_engine, Session

from src.thinkflow.storage.models import Thought


@pytest.fixture
def memory_engine():
    """Create an in-memory SQLite engine for testing"""
    engine = create_engine("sqlite:///:memory:", echo=False)
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture
def memory_session(memory_engine):
    """Create a database session using the in-memory engine"""
    with Session(memory_engine) as session:
        yield session


@pytest.fixture
def sample_thoughts():
    """Create sample thoughts for testing"""
    return [
        Thought(content="First sample thought", source="text", device="desktop"),
        Thought(content="Second sample thought", source="voice", device="mobile"),
        Thought(content="Third sample thought", source="text", device="tablet"),
    ]


@pytest.fixture
def populated_session(memory_session, sample_thoughts):
    """Create a session with sample thoughts already added"""
    for thought in sample_thoughts:
        memory_session.add(thought)
    memory_session.commit()
    
    # Refresh all thoughts to ensure they have IDs
    for thought in sample_thoughts:
        memory_session.refresh(thought)
    
    return memory_session