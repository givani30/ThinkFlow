"""
Unit tests for storage models.
"""

import pytest
import uuid
from datetime import datetime
from sqlmodel import SQLModel, create_engine, Session, select

from src.thinkflow.storage.models import Thought


class TestThoughtModel:
    """Test cases for Thought model"""
    
    def setup_method(self):
        """Set up test fixtures with in-memory database"""
        self.engine = create_engine("sqlite:///:memory:", echo=False)
        SQLModel.metadata.create_all(self.engine)
    
    def test_thought_creation_with_defaults(self):
        """Test creating a thought with default values"""
        thought = Thought(content="Test thought", source="text")
        
        assert thought.content == "Test thought"
        assert thought.source == "text"
        assert thought.device == "desktop"  # Default value
        assert thought.parent_id is None  # Default value
        assert isinstance(thought.id, str)
        assert len(thought.id) == 36  # UUID4 string length
        assert isinstance(thought.timestamp, datetime)
    
    def test_thought_creation_with_all_fields(self):
        """Test creating a thought with all fields specified"""
        custom_id = str(uuid.uuid4())
        custom_timestamp = datetime(2024, 1, 1, 12, 0, 0)
        
        thought = Thought(
            id=custom_id,
            content="Custom thought",
            timestamp=custom_timestamp,
            source="voice",
            parent_id="parent-123",
            device="mobile"
        )
        
        assert thought.id == custom_id
        assert thought.content == "Custom thought"
        assert thought.timestamp == custom_timestamp
        assert thought.source == "voice"
        assert thought.parent_id == "parent-123"
        assert thought.device == "mobile"
    
    def test_thought_uuid_generation(self):
        """Test that each thought gets a unique UUID"""
        thought1 = Thought(content="Thought 1", source="text")
        thought2 = Thought(content="Thought 2", source="text")
        
        assert thought1.id != thought2.id
        assert len(thought1.id) == 36
        assert len(thought2.id) == 36
        
        # Verify they're valid UUIDs
        uuid.UUID(thought1.id)
        uuid.UUID(thought2.id)
    
    def test_thought_timestamp_auto_generation(self):
        """Test that timestamps are automatically generated"""
        before = datetime.now()
        thought = Thought(content="Timestamped thought", source="text")
        after = datetime.now()
        
        assert before <= thought.timestamp <= after
    
    def test_thought_database_persistence(self):
        """Test that thoughts can be saved to and loaded from database"""
        with Session(self.engine) as session:
            thought = Thought(
                content="Persistent thought",
                source="voice",
                device="tablet"
            )
            
            session.add(thought)
            session.commit()
            session.refresh(thought)
            
            # Verify the thought was saved
            saved_id = thought.id
            
            # Clear session and reload
            session.expunge_all()
            reloaded_thought = session.get(Thought, saved_id)
            
            assert reloaded_thought is not None
            assert reloaded_thought.content == "Persistent thought"
            assert reloaded_thought.source == "voice"
            assert reloaded_thought.device == "tablet"
            assert reloaded_thought.parent_id is None
    
    def test_thought_parent_child_relationship(self):
        """Test parent-child relationship between thoughts"""
        with Session(self.engine) as session:
            # Create parent thought
            parent = Thought(content="Parent thought", source="text")
            session.add(parent)
            session.commit()
            session.refresh(parent)
            
            # Create child thought
            child = Thought(
                content="Child thought",
                source="text",
                parent_id=parent.id
            )
            session.add(child)
            session.commit()
            session.refresh(child)
            
            assert child.parent_id == parent.id
            
            # Verify both can be retrieved
            all_thoughts = session.exec(select(Thought)).all()
            assert len(all_thoughts) == 2
            
            # Find parent and child
            saved_parent = next(t for t in all_thoughts if t.id == parent.id)
            saved_child = next(t for t in all_thoughts if t.id == child.id)
            
            assert saved_parent.parent_id is None
            assert saved_child.parent_id == saved_parent.id


@pytest.mark.parametrize("content,source,device,parent_id", [
    ("Simple text", "text", "desktop", None),
    ("Voice memo", "voice", "mobile", None),
    ("Long text content with multiple words and sentences", "text", "tablet", None),
    ("Child thought", "text", "desktop", "parent-uuid-123"),
    ("", "text", "desktop", None),  # Empty content should be allowed at model level
    ("Special chars: àáâãäåæçèéêë 中文 🎤", "voice", "laptop", None),
])
def test_thought_creation_parametrized(content, source, device, parent_id):
    """Parametrized test for various thought creation scenarios"""
    thought = Thought(
        content=content,
        source=source,
        device=device,
        parent_id=parent_id
    )
    
    assert thought.content == content
    assert thought.source == source
    assert thought.device == device
    assert thought.parent_id == parent_id
    assert isinstance(thought.id, str)
    assert isinstance(thought.timestamp, datetime)