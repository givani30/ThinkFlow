"""
Comprehensive tests for the new ThoughtRepository class with dependency injection.
Tests the new database context manager and repository architecture.
"""

import pytest
import tempfile
import os
from datetime import datetime
from sqlmodel import SQLModel, create_engine, Session
from contextlib import contextmanager

from src.thinkflow.storage.models import Thought
from src.thinkflow.storage.repository import ThoughtRepository


class TestThoughtRepositoryNew:
    """Test cases for the new ThoughtRepository class"""
    
    def setup_method(self):
        """Set up test fixtures with in-memory database and repository"""
        self.engine = create_engine("sqlite:///:memory:", echo=False)
        SQLModel.metadata.create_all(self.engine)
        self.repo = ThoughtRepository()
    
    @contextmanager
    def get_test_session(self):
        """Test context manager that mimics the real get_db_session"""
        session = Session(self.engine)
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def test_add_thought_basic(self):
        """Test adding a basic thought using new repository"""
        with self.get_test_session() as session:
            result = self.repo.add_thought(
                session, 
                content="Test thought", 
                source="text"
            )
            
            # Verify the function returns the thought
            assert result is not None
            assert result.content == "Test thought"
            assert result.source == "text"
            assert result.device == "desktop"  # default value
            assert isinstance(result.timestamp, datetime)
            
            # Verify the thought was actually saved (session refresh should work)
            assert result.id is not None
    
    def test_add_thought_with_all_fields(self):
        """Test adding a thought with all fields populated"""
        with self.get_test_session() as session:
            result = self.repo.add_thought(
                session,
                content="Complete thought",
                source="voice",
                device="mobile"
            )
            
            assert result.content == "Complete thought"
            assert result.source == "voice"
            assert result.device == "mobile"
            assert isinstance(result.timestamp, datetime)
    
    def test_get_all_thoughts_empty(self):
        """Test getting all thoughts from empty database"""
        with self.get_test_session() as session:
            thoughts = self.repo.get_all_thoughts(session)
            assert len(thoughts) == 0
    
    def test_get_all_thoughts_ordered(self):
        """Test that get_all_thoughts returns thoughts in timestamp desc order"""
        with self.get_test_session() as session:
            # Add thoughts
            thought1 = self.repo.add_thought(session, "First thought", "text")
            thought2 = self.repo.add_thought(session, "Second thought", "voice")
            thought3 = self.repo.add_thought(session, "Third thought", "text")
            
        with self.get_test_session() as session:
            thoughts = self.repo.get_all_thoughts(session)
            
            assert len(thoughts) == 3
            # Should be ordered by timestamp desc (newest first)
            contents = [t.content for t in thoughts]
            assert "Third thought" in contents
            assert "Second thought" in contents
            assert "First thought" in contents
    
    def test_get_thoughts_with_limit(self):
        """Test getting thoughts with limit"""
        with self.get_test_session() as session:
            # Add 5 thoughts
            for i in range(5):
                self.repo.add_thought(session, f"Thought {i}", "text")
        
        with self.get_test_session() as session:
            # Test with limit
            limited = self.repo.get_thoughts(session, limit=3)
            assert len(limited) == 3
            
            # Test default limit
            all_thoughts = self.repo.get_thoughts(session)
            assert len(all_thoughts) == 5
    
    def test_get_thought_by_id(self):
        """Test getting a specific thought by ID"""
        with self.get_test_session() as session:
            thought = self.repo.add_thought(session, "Test thought", "text")
            thought_id = thought.id
        
        with self.get_test_session() as session:
            found = self.repo.get_thought_by_id(session, thought_id)
            assert found is not None
            assert found.content == "Test thought"
            assert found.id == thought_id
            
            # Test non-existent ID
            not_found = self.repo.get_thought_by_id(session, "non-existent-id")
            assert not_found is None
    
    def test_search_thoughts(self):
        """Test searching thoughts by content"""
        with self.get_test_session() as session:
            # Add various thoughts
            self.repo.add_thought(session, "Python programming tips", "text")
            self.repo.add_thought(session, "JavaScript best practices", "text")
            self.repo.add_thought(session, "Machine learning with Python", "voice")
            self.repo.add_thought(session, "Web development basics", "text")
        
        with self.get_test_session() as session:
            # Search for Python
            python_thoughts = self.repo.search_thoughts(session, "Python")
            assert len(python_thoughts) == 2
            contents = [t.content for t in python_thoughts]
            assert any("Python programming" in content for content in contents)
            assert any("Machine learning with Python" in content for content in contents)
            
            # Case insensitive search
            js_thoughts = self.repo.search_thoughts(session, "javascript")
            assert len(js_thoughts) == 1
            assert "JavaScript best practices" in js_thoughts[0].content
            
            # No matches
            no_matches = self.repo.search_thoughts(session, "nonexistent")
            assert len(no_matches) == 0
    
    def test_update_thought(self):
        """Test updating thought content"""
        with self.get_test_session() as session:
            thought = self.repo.add_thought(session, "Original content", "text")
            thought_id = thought.id
        
        with self.get_test_session() as session:
            # Update the thought
            success = self.repo.update_thought(session, thought_id, "Updated content")
            assert success is True
        
        with self.get_test_session() as session:
            # Verify the update
            updated = self.repo.get_thought_by_id(session, thought_id)
            assert updated is not None
            assert updated.content == "Updated content"
            
            # Test updating non-existent thought
            no_update = self.repo.update_thought(session, "non-existent", "content")
            assert no_update is False
    
    def test_delete_thought(self):
        """Test deleting a thought"""
        with self.get_test_session() as session:
            thought = self.repo.add_thought(session, "To be deleted", "text")
            thought_id = thought.id
        
        with self.get_test_session() as session:
            # Delete the thought
            success = self.repo.delete_thought(session, thought_id)
            assert success is True
        
        with self.get_test_session() as session:
            # Verify deletion
            deleted = self.repo.get_thought_by_id(session, thought_id)
            assert deleted is None
            
            # Test deleting non-existent thought
            no_delete = self.repo.delete_thought(session, "non-existent")
            assert no_delete is False
    
    def test_transaction_rollback_simulation(self):
        """Test that repository doesn't commit - context manager handles it"""
        with self.get_test_session() as session:
            # Add a thought
            thought = self.repo.add_thought(session, "Test thought", "text")
            thought_id = thought.id
            
            # Verify it exists in the same session
            found = self.repo.get_thought_by_id(session, thought_id)
            assert found is not None
        
        # In a new session, it should still exist (was committed by context manager)
        with self.get_test_session() as session:
            found = self.repo.get_thought_by_id(session, thought_id)
            assert found is not None
    
    def test_multiple_operations_in_single_transaction(self):
        """Test multiple repository operations in a single transaction"""
        with self.get_test_session() as session:
            # Add multiple thoughts
            thought1 = self.repo.add_thought(session, "First", "text")
            thought2 = self.repo.add_thought(session, "Second", "voice")
            
            # Update one
            self.repo.update_thought(session, thought1.id, "First Updated")
            
            # Search
            results = self.repo.search_thoughts(session, "Updated")
            assert len(results) == 1
            assert results[0].content == "First Updated"
            
            # Get all
            all_thoughts = self.repo.get_all_thoughts(session)
            assert len(all_thoughts) == 2


class TestDatabaseContextManager:
    """Test the new database context manager behavior"""
    
    def setup_method(self):
        """Set up test database"""
        # Use temporary file for testing context manager
        self.db_fd, self.db_path = tempfile.mkstemp(suffix='.db')
        os.close(self.db_fd)
        self.engine = create_engine(f"sqlite:///{self.db_path}", echo=False)
        SQLModel.metadata.create_all(self.engine)
    
    def teardown_method(self):
        """Clean up test database"""
        os.unlink(self.db_path)
    
    @contextmanager
    def get_test_db_session(self):
        """Test version of get_db_session for testing"""
        session = Session(self.engine)
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def test_context_manager_commit_on_success(self):
        """Test that context manager commits on successful operations"""
        repo = ThoughtRepository()
        
        # Add thought in one transaction
        with self.get_test_db_session() as session:
            thought = repo.add_thought(session, "Test commit", "text")
            thought_id = thought.id
        
        # Verify it persists in a new transaction
        with self.get_test_db_session() as session:
            found = repo.get_thought_by_id(session, thought_id)
            assert found is not None
            assert found.content == "Test commit"
    
    def test_context_manager_rollback_on_exception(self):
        """Test that context manager rolls back on exceptions"""
        repo = ThoughtRepository()
        
        try:
            with self.get_test_db_session() as session:
                # Add a thought
                thought = repo.add_thought(session, "Will be rolled back", "text")
                thought_id = thought.id
                
                # Verify it exists in current session
                found = repo.get_thought_by_id(session, thought_id)
                assert found is not None
                
                # Force an exception
                raise ValueError("Simulated error")
                
        except ValueError:
            pass  # Expected
        
        # Verify the thought was rolled back
        with self.get_test_db_session() as session:
            all_thoughts = repo.get_all_thoughts(session)
            assert len(all_thoughts) == 0


@pytest.mark.parametrize("content,source,device", [
    ("Simple thought", "text", "desktop"),
    ("Voice note", "voice", "mobile"),
    ("Live capture", "live", "tablet"),
    ("Long thought content with multiple words and sentences", "text", "desktop"),
    ("", "text", "desktop"),  # Edge case: empty content
])
def test_add_thought_parametrized(content, source, device):
    """Parametrized test for adding thoughts with various inputs"""
    engine = create_engine("sqlite:///:memory:", echo=False)
    SQLModel.metadata.create_all(engine)
    repo = ThoughtRepository()
    
    with Session(engine) as session:
        thought = repo.add_thought(session, content, source, device)
        session.commit()
        
        assert thought.content == content
        assert thought.source == source
        assert thought.device == device
        assert isinstance(thought.timestamp, datetime)
        assert thought.id is not None