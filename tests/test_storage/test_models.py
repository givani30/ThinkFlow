"""
Unit tests for storage models.
"""

import pytest
import uuid
from datetime import datetime
from sqlmodel import SQLModel, create_engine, Session, select
from unittest.mock import patch
import time

from thinkflow.storage.models import Thought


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


class TestThoughtModelNewFields:
    """Test cases for new Thought model fields"""
    
    def setup_method(self):
        """Set up test fixtures with in-memory database"""
        self.engine = create_engine("sqlite:///:memory:", echo=False)
        SQLModel.metadata.create_all(self.engine)
    
    def test_thought_creation_with_new_fields_defaults(self):
        """Test that new fields have correct default values"""
        thought = Thought(content="Test thought", source="text")
        
        assert thought.language is None
        assert thought.confidence is None
        assert thought.processing_time is None
        assert thought.word_count is None
        assert thought.tags == []
        assert thought.thought_metadata == {}
        assert isinstance(thought.updated_at, datetime)
    
    def test_thought_creation_with_all_new_fields(self):
        """Test creating a thought with all new fields specified"""
        custom_timestamp = datetime(2024, 1, 1, 12, 0, 0)
        tags = ["test", "new", "fields"]
        metadata = {"version": 1, "source_info": {"model": "test"}}
        
        thought = Thought(
            content="Complete thought",
            source="voice",
            language="en",
            confidence=0.95,
            processing_time=1.23,
            word_count=2,
            tags=tags,
            thought_metadata=metadata,
            updated_at=custom_timestamp
        )
        
        assert thought.language == "en"
        assert thought.confidence == 0.95
        assert thought.processing_time == 1.23
        assert thought.word_count == 2
        assert thought.tags == tags
        assert thought.thought_metadata == metadata
        assert thought.updated_at == custom_timestamp
    
    def test_thought_json_fields_serialization(self):
        """Test that JSON fields are properly serialized/deserialized"""
        complex_tags = ["tag1", "tag2", "special-chars-àáâã"]
        complex_metadata = {
            "nested": {"key": "value", "number": 42},
            "list": [1, 2, 3],
            "unicode": "🎤 中文",
            "boolean": True,
            "null": None
        }
        
        thought = Thought(
            content="JSON test",
            source="test",
            tags=complex_tags,
            thought_metadata=complex_metadata
        )
        
        assert thought.tags == complex_tags
        assert thought.thought_metadata == complex_metadata
        assert thought.thought_metadata["nested"]["key"] == "value"
        assert thought.thought_metadata["nested"]["number"] == 42
        assert thought.thought_metadata["list"] == [1, 2, 3]
        assert thought.thought_metadata["unicode"] == "🎤 中文"
        assert thought.thought_metadata["boolean"] is True
        assert thought.thought_metadata["null"] is None
    
    def test_thought_database_persistence_with_new_fields(self):
        """Test that thoughts with new fields can be saved to and loaded from database"""
        with Session(self.engine) as session:
            original_thought = Thought(
                content="Persistent thought with new fields",
                source="voice",
                language="nl",
                confidence=0.87,
                processing_time=2.45,
                word_count=5,
                tags=["persistent", "test"],
                thought_metadata={"test": True, "version": 2}
            )
            
            session.add(original_thought)
            session.commit()
            session.refresh(original_thought)
            
            # Store the ID for retrieval
            thought_id = original_thought.id
            
            # Clear session and reload
            session.expunge_all()
            reloaded_thought = session.get(Thought, thought_id)
            
            assert reloaded_thought is not None
            assert reloaded_thought.content == "Persistent thought with new fields"
            assert reloaded_thought.source == "voice"
            assert reloaded_thought.language == "nl"
            assert reloaded_thought.confidence == 0.87
            assert reloaded_thought.processing_time == 2.45
            assert reloaded_thought.word_count == 5
            assert reloaded_thought.tags == ["persistent", "test"]
            assert reloaded_thought.thought_metadata == {"test": True, "version": 2}
            assert isinstance(reloaded_thought.updated_at, datetime)
    
    def test_thought_updated_at_auto_generation(self):
        """Test that updated_at is automatically generated"""
        before = datetime.now()
        thought = Thought(content="Updated timestamp test", source="text")
        after = datetime.now()
        
        assert before <= thought.updated_at <= after
    
    def test_thought_updated_at_on_modification(self):
        """Test that updated_at is updated when the thought is modified"""
        with Session(self.engine) as session:
            thought = Thought(content="Original content", source="text")
            session.add(thought)
            session.commit()
            session.refresh(thought)
            
            original_updated_at = thought.updated_at
            
            # Wait a bit to ensure time difference
            time.sleep(0.01)
            
            # Update the thought
            thought.content = "Modified content"
            session.add(thought)
            session.commit()
            session.refresh(thought)
            
            # The updated_at should be different (newer)
            assert thought.updated_at > original_updated_at
    
    def test_thought_empty_json_fields(self):
        """Test that empty JSON fields work correctly"""
        thought = Thought(
            content="Empty JSON test",
            source="test",
            tags=[],
            thought_metadata={}
        )
        
        assert thought.tags == []
        assert thought.thought_metadata == {}
        assert isinstance(thought.tags, list)
        assert isinstance(thought.thought_metadata, dict)
    
    def test_thought_language_validation(self):
        """Test language field with various valid values"""
        # Test with None (default)
        thought1 = Thought(content="Test", source="text")
        assert thought1.language is None
        
        # Test with language codes
        thought2 = Thought(content="Test", source="text", language="en")
        assert thought2.language == "en"
        
        thought3 = Thought(content="Test", source="text", language="nl")
        assert thought3.language == "nl"
        
        # Test with longer language codes
        thought4 = Thought(content="Test", source="text", language="en-US")
        assert thought4.language == "en-US"
    
    def test_thought_confidence_validation(self):
        """Test confidence field with various valid values"""
        # Test with None (default)
        thought1 = Thought(content="Test", source="text")
        assert thought1.confidence is None
        
        # Test with float values
        thought2 = Thought(content="Test", source="text", confidence=0.0)
        assert thought2.confidence == 0.0
        
        thought3 = Thought(content="Test", source="text", confidence=0.5)
        assert thought3.confidence == 0.5
        
        thought4 = Thought(content="Test", source="text", confidence=1.0)
        assert thought4.confidence == 1.0
        
        # Test with high precision
        thought5 = Thought(content="Test", source="text", confidence=0.999999)
        assert thought5.confidence == 0.999999
    
    def test_thought_processing_time_validation(self):
        """Test processing_time field with various valid values"""
        # Test with None (default)
        thought1 = Thought(content="Test", source="text")
        assert thought1.processing_time is None
        
        # Test with float values
        thought2 = Thought(content="Test", source="text", processing_time=0.0)
        assert thought2.processing_time == 0.0
        
        thought3 = Thought(content="Test", source="text", processing_time=1.5)
        assert thought3.processing_time == 1.5
        
        thought4 = Thought(content="Test", source="text", processing_time=60.123)
        assert thought4.processing_time == 60.123
    
    def test_thought_word_count_validation(self):
        """Test word_count field with various valid values"""
        # Test with None (default)
        thought1 = Thought(content="Test", source="text")
        assert thought1.word_count is None
        
        # Test with integer values
        thought2 = Thought(content="Test", source="text", word_count=0)
        assert thought2.word_count == 0
        
        thought3 = Thought(content="Test", source="text", word_count=5)
        assert thought3.word_count == 5
        
        thought4 = Thought(content="Test", source="text", word_count=1000)
        assert thought4.word_count == 1000


@pytest.mark.parametrize("language,confidence,processing_time,word_count,tags,metadata", [
    (None, None, None, None, [], {}),
    ("en", 0.95, 1.2, 5, ["test"], {"key": "value"}),
    ("nl", 0.87, 2.45, 10, ["dutch", "test"], {"lang": "nl", "model": "large"}),
    ("en-US", 1.0, 0.5, 1, ["single"], {"precision": "high"}),
    ("fr", 0.0, 0.0, 0, [], {}),
    ("de", 0.999, 999.999, 999, ["many", "tags", "here"], {"complex": {"nested": True}}),
])
def test_thought_new_fields_parametrized(language, confidence, processing_time, word_count, tags, metadata):
    """Parametrized test for various new field combinations"""
    thought = Thought(
        content="Parametrized test",
        source="test",
        language=language,
        confidence=confidence,
        processing_time=processing_time,
        word_count=word_count,
        tags=tags,
        thought_metadata=metadata
    )
    
    assert thought.language == language
    assert thought.confidence == confidence
    assert thought.processing_time == processing_time
    assert thought.word_count == word_count
    assert thought.tags == tags
    assert thought.thought_metadata == metadata
    assert isinstance(thought.updated_at, datetime)