"""Test fixtures for export module tests."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock
from sqlmodel import Session

from thinkflow.storage.models import Thought
from thinkflow.storage.repository import ThoughtRepository


@pytest.fixture
def mock_repository():
    """Create a mock ThoughtRepository for testing."""
    return Mock(spec=ThoughtRepository)


@pytest.fixture
def sample_thoughts():
    """Create sample thoughts for testing."""
    base_time = datetime(2024, 1, 15, 10, 0, 0)
    
    return [
        Thought(
            id="1",
            content="First thought of the day",
            timestamp=base_time,
            source="text",
            device="desktop",
            language="en",
            confidence=0.95,
            word_count=5
        ),
        Thought(
            id="2", 
            content="Second thought, much longer content that goes on for a while and contains multiple sentences. This should trigger different formatting behavior.",
            timestamp=base_time + timedelta(hours=2),
            source="voice",
            device="mobile",
            language="en",
            confidence=0.88,
            processing_time=1.5,
            word_count=25
        ),
        Thought(
            id="3",
            content="Third thought from yesterday",
            timestamp=base_time - timedelta(days=1),
            source="text",
            device="desktop",
            word_count=4
        ),
        Thought(
            id="4",
            content="Een Nederlandse gedachte",
            timestamp=base_time + timedelta(hours=4),
            source="voice",
            device="desktop", 
            language="nl",
            confidence=0.92,
            word_count=3
        ),
        Thought(
            id="5",
            content="Final thought of the week",
            timestamp=base_time + timedelta(days=2),
            source="text",
            device="mobile",
            word_count=5
        )
    ]


@pytest.fixture
def mock_session():
    """Create a mock database session."""
    return Mock(spec=Session)