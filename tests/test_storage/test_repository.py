"""
Unit tests for storage repository functions.
"""

import pytest
from datetime import datetime
from sqlmodel import SQLModel, create_engine, Session, select

from src.thinkflow.storage.models import Thought
from src.thinkflow.storage.repository import add_thought, get_thoughts


class TestThoughtRepository:
    """Test cases for thought repository functions"""
    
    def setup_method(self):
        """Set up test fixtures with in-memory database"""
        self.engine = create_engine("sqlite:///:memory:", echo=False)
        SQLModel.metadata.create_all(self.engine)
    
    def test_add_thought_basic(self):
        """Test adding a basic thought to the database"""
        with Session(self.engine) as session:
            thought = Thought(content="Test thought", source="text")
            original_id = thought.id
            
            result = add_thought(session, thought)
            
            # Verify the function returns the thought
            assert result is not None
            assert result.id == original_id
            assert result.content == "Test thought"
            assert result.source == "text"
            
            # Verify the thought was actually saved
            saved_thought = session.get(Thought, original_id)
            assert saved_thought is not None
            assert saved_thought.content == "Test thought"
    
    def test_add_thought_with_all_fields(self):
        """Test adding a thought with all fields populated"""
        with Session(self.engine) as session:
            thought = Thought(
                content="Complete thought",
                source="voice",
                device="mobile",
                parent_id="parent-123"
            )
            
            result = add_thought(session, thought)
            
            assert result.content == "Complete thought"
            assert result.source == "voice"
            assert result.device == "mobile"
            assert result.parent_id == "parent-123"
            assert isinstance(result.timestamp, datetime)
    
    def test_add_multiple_thoughts(self):
        """Test adding multiple thoughts"""
        with Session(self.engine) as session:
            thought1 = Thought(content="First thought", source="text")
            thought2 = Thought(content="Second thought", source="voice")
            thought3 = Thought(content="Third thought", source="text")
            
            result1 = add_thought(session, thought1)
            result2 = add_thought(session, thought2)
            result3 = add_thought(session, thought3)
            
            # Verify all thoughts were saved with unique IDs
            assert result1.id != result2.id != result3.id
            assert result1.content == "First thought"
            assert result2.content == "Second thought"
            assert result3.content == "Third thought"
            
            # Verify they exist in database
            all_thoughts = session.exec(select(Thought)).all()
            assert len(all_thoughts) == 3
    
    def test_get_thoughts_empty_database(self):
        """Test getting thoughts from empty database"""
        with Session(self.engine) as session:
            thoughts = get_thoughts(session)
            
            assert thoughts == []
            assert len(thoughts) == 0
    
    def test_get_thoughts_single_thought(self):
        """Test getting thoughts with single thought in database"""
        with Session(self.engine) as session:
            # Add a thought
            thought = Thought(content="Single thought", source="text")
            add_thought(session, thought)
            
            # Retrieve thoughts
            thoughts = get_thoughts(session)
            
            assert len(thoughts) == 1
            assert thoughts[0].content == "Single thought"
            assert thoughts[0].source == "text"
    
    def test_get_thoughts_multiple_thoughts(self):
        """Test getting multiple thoughts"""
        with Session(self.engine) as session:
            # Add multiple thoughts
            thoughts_data = [
                ("First thought", "text"),
                ("Second thought", "voice"),
                ("Third thought", "text"),
                ("Fourth thought", "voice"),
                ("Fifth thought", "text")
            ]
            
            for content, source in thoughts_data:
                thought = Thought(content=content, source=source)
                add_thought(session, thought)
            
            # Retrieve thoughts
            retrieved_thoughts = get_thoughts(session)
            
            assert len(retrieved_thoughts) == 5
            
            # Verify content matches (order might vary)
            retrieved_contents = [t.content for t in retrieved_thoughts]
            expected_contents = [content for content, _ in thoughts_data]
            
            for expected_content in expected_contents:
                assert expected_content in retrieved_contents
    
    def test_get_thoughts_with_limit(self):
        """Test getting thoughts with limit parameter"""
        with Session(self.engine) as session:
            # Add 10 thoughts
            for i in range(10):
                thought = Thought(content=f"Thought {i}", source="text")
                add_thought(session, thought)
            
            # Test default limit (20)
            all_thoughts = get_thoughts(session)
            assert len(all_thoughts) == 10
            
            # Test custom limits
            limited_thoughts_5 = get_thoughts(session, limit=5)
            assert len(limited_thoughts_5) == 5
            
            limited_thoughts_3 = get_thoughts(session, limit=3)
            assert len(limited_thoughts_3) == 3
            
            limited_thoughts_15 = get_thoughts(session, limit=15)
            assert len(limited_thoughts_15) == 10  # Can't return more than exist
    
    def test_get_thoughts_limit_larger_than_count(self):
        """Test getting thoughts with limit larger than available count"""
        with Session(self.engine) as session:
            # Add 3 thoughts
            for i in range(3):
                thought = Thought(content=f"Thought {i}", source="text")
                add_thought(session, thought)
            
            # Request 10 thoughts
            thoughts = get_thoughts(session, limit=10)
            
            assert len(thoughts) == 3  # Should return all available
    
    def test_get_thoughts_zero_limit(self):
        """Test getting thoughts with zero limit"""
        with Session(self.engine) as session:
            # Add some thoughts
            for i in range(5):
                thought = Thought(content=f"Thought {i}", source="text")
                add_thought(session, thought)
            
            # Request 0 thoughts
            thoughts = get_thoughts(session, limit=0)
            
            assert len(thoughts) == 0
    
    def test_thought_ordering(self):
        """Test that thoughts maintain proper ordering"""
        with Session(self.engine) as session:
            # Add thoughts with slight delays to ensure different timestamps
            import time
            
            thought1 = Thought(content="First", source="text")
            add_thought(session, thought1)
            
            time.sleep(0.001)  # Small delay
            
            thought2 = Thought(content="Second", source="text")
            add_thought(session, thought2)
            
            time.sleep(0.001)
            
            thought3 = Thought(content="Third", source="text")
            add_thought(session, thought3)
            
            # Retrieve thoughts
            thoughts = get_thoughts(session)
            
            # Verify we have all thoughts
            assert len(thoughts) == 3
            contents = [t.content for t in thoughts]
            assert "First" in contents
            assert "Second" in contents
            assert "Third" in contents
    
    def test_add_thought_with_parent_relationship(self):
        """Test adding thoughts with parent-child relationships"""
        with Session(self.engine) as session:
            # Add parent thought
            parent = Thought(content="Parent thought", source="text")
            parent_result = add_thought(session, parent)
            
            # Add child thought
            child = Thought(
                content="Child thought",
                source="text",
                parent_id=parent_result.id
            )
            child_result = add_thought(session, child)
            
            # Verify relationship
            assert child_result.parent_id == parent_result.id
            
            # Retrieve and verify both exist
            all_thoughts = get_thoughts(session)
            assert len(all_thoughts) == 2
            
            # Find parent and child in results
            parent_found = next((t for t in all_thoughts if t.id == parent_result.id), None)
            child_found = next((t for t in all_thoughts if t.id == child_result.id), None)
            
            assert parent_found is not None
            assert child_found is not None
            assert parent_found.parent_id is None
            assert child_found.parent_id == parent_found.id


@pytest.mark.parametrize("limit,expected_count", [
    (1, 1),
    (5, 5),
    (10, 7),  # Only 7 thoughts exist
    (20, 7),  # Default limit, but only 7 exist
    (0, 0),
    (100, 7),
])
def test_get_thoughts_limit_parametrized(limit, expected_count):
    """Parametrized test for get_thoughts limit functionality"""
    engine = create_engine("sqlite:///:memory:", echo=False)
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        # Add 7 thoughts
        for i in range(7):
            thought = Thought(content=f"Thought {i}", source="text")
            add_thought(session, thought)
        
        # Test limit
        thoughts = get_thoughts(session, limit=limit)
        assert len(thoughts) == expected_count