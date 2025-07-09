"""
Tests for AI interactions functionality in the ThoughtRepository.
Tests the database schema and repository methods for AI interactions.
"""

import pytest
import tempfile
import os
from sqlmodel import Session
from datetime import datetime

from thinkflow.storage.models import Thought, AIInteraction
from thinkflow.storage.repository import ThoughtRepository


class TestAIInteractions:
    """Test cases for AI interactions functionality"""
    
    def setup_method(self):
        """Set up test fixtures with repository"""
        self.repo = ThoughtRepository()
        
    def _setup_test_thought(self, engine):
        """Helper method to set up a test thought"""
        with Session(engine) as session:
            self.test_thought = self.repo.add_thought(session, "Test thought for AI", "text")
            session.commit()
            session.refresh(self.test_thought)
            self.test_thought_id = self.test_thought.id
            return self.test_thought_id
    
    def teardown_method(self):
        """Clean up test database"""
        pass
    
    def test_add_ai_interaction(self, engine):
        """Test adding a new AI interaction"""
        test_thought_id = self._setup_test_thought(engine)
        
        with Session(engine) as session:
            interaction = self.repo.add_ai_interaction(
                session=session,
                thought_id=test_thought_id,
                prompt_template="enhance",
                response_text="This is an enhanced version of the thought.",
                llm_model="gpt-4",
                user_query="Make this better",
                llm_metadata='{"tokens": 50, "cost": 0.001}'
            )
            session.commit()
            
            assert interaction.thought_id == test_thought_id
            assert interaction.prompt_template == "enhance"
            assert interaction.response_text == "This is an enhanced version of the thought."
            assert interaction.llm_model == "gpt-4"
            assert interaction.user_query == "Make this better"
            assert interaction.llm_metadata == '{"tokens": 50, "cost": 0.001}'
            assert interaction.id is not None
            assert isinstance(interaction.timestamp, datetime)
    
    def test_add_ai_interaction_minimal(self, engine):
        """Test adding AI interaction with minimal required fields"""
        test_thought_id = self._setup_test_thought(engine)
        
        with Session(engine) as session:
            interaction = self.repo.add_ai_interaction(
                session=session,
                thought_id=test_thought_id,
                prompt_template="critique",
                response_text="Critical analysis of the thought.",
                llm_model="claude-3"
            )
            session.commit()
            
            assert interaction.thought_id == test_thought_id
            assert interaction.prompt_template == "critique"
            assert interaction.response_text == "Critical analysis of the thought."
            assert interaction.llm_model == "claude-3"
            assert interaction.user_query is None
            assert interaction.llm_metadata is None
    
    def test_get_interactions_for_thought(self, engine):
        """Test retrieving AI interactions for a specific thought"""
        test_thought_id = self._setup_test_thought(engine)
        
        with Session(engine) as session:
            # Add multiple interactions
            interaction1 = self.repo.add_ai_interaction(
                session, self.test_thought_id, "enhance", "Enhanced version", "gpt-4"
            )
            interaction2 = self.repo.add_ai_interaction(
                session, self.test_thought_id, "critique", "Critical analysis", "claude-3"
            )
            session.commit()
            
            # Retrieve interactions
            interactions = self.repo.get_interactions_for_thought(session, self.test_thought_id)
            
            assert len(interactions) == 2
            # Should be ordered by timestamp desc (newest first)
            assert interactions[0].id == interaction2.id  # Last added should be first
            assert interactions[1].id == interaction1.id
    
    def test_get_interactions_for_nonexistent_thought(self, engine):
        """Test retrieving interactions for non-existent thought"""
        with Session(engine) as session:
            interactions = self.repo.get_interactions_for_thought(session, "nonexistent-id")
            assert len(interactions) == 0
    
    def test_get_all_interactions(self, engine):
        """Test retrieving all AI interactions"""
        test_thought_id = self._setup_test_thought(engine)
        
        # Add another thought and interactions
        with Session(engine) as session:
            thought2 = self.repo.add_thought(session, "Second thought", "voice")
            session.commit()
            session.refresh(thought2)
            thought2_id = thought2.id
        
        with Session(engine) as session:
            # Add interactions to both thoughts
            interaction1 = self.repo.add_ai_interaction(session, test_thought_id, "enhance", "Enhanced 1", "gpt-4")
            interaction2 = self.repo.add_ai_interaction(session, thought2_id, "critique", "Critique 1", "claude-3")
            interaction3 = self.repo.add_ai_interaction(session, test_thought_id, "summarize", "Summary 1", "gpt-3.5")
            session.commit()
            
            # Retrieve all interactions
            all_interactions = self.repo.get_all_interactions(session)
            
            assert len(all_interactions) == 3
            # Should be ordered by timestamp desc
            assert all_interactions[0].prompt_template == "summarize"  # Last added
            assert all_interactions[1].prompt_template == "critique"
            assert all_interactions[2].prompt_template == "enhance"   # First added
    
    def test_get_all_interactions_with_limit(self, engine):
        """Test retrieving all interactions with limit"""
        test_thought_id = self._setup_test_thought(engine)
        
        with Session(engine) as session:
            # Add multiple interactions
            for i in range(5):
                self.repo.add_ai_interaction(
                    session, test_thought_id, f"template_{i}", f"Response {i}", "gpt-4"
                )
            session.commit()
            
            # Test limit
            limited_interactions = self.repo.get_all_interactions(session, limit=3)
            assert len(limited_interactions) == 3
    
    def test_get_interaction_by_id(self, engine):
        """Test retrieving specific interaction by ID"""
        test_thought_id = self._setup_test_thought(engine)
        
        with Session(engine) as session:
            interaction = self.repo.add_ai_interaction(
                session, test_thought_id, "enhance", "Enhanced thought", "gpt-4"
            )
            session.commit()
            session.refresh(interaction)
            interaction_id = interaction.id
            
            # Retrieve by ID
            retrieved = self.repo.get_interaction_by_id(session, interaction_id)
            
            assert retrieved is not None
            assert retrieved.id == interaction_id
            assert retrieved.thought_id == test_thought_id
            assert retrieved.prompt_template == "enhance"
            assert retrieved.response_text == "Enhanced thought"
    
    def test_get_interaction_by_nonexistent_id(self, engine):
        """Test retrieving interaction with non-existent ID"""
        with Session(engine) as session:
            retrieved = self.repo.get_interaction_by_id(session, 99999)
            assert retrieved is None
    
    def test_delete_interaction(self, engine):
        """Test deleting an AI interaction"""
        test_thought_id = self._setup_test_thought(engine)
        
        with Session(engine) as session:
            interaction = self.repo.add_ai_interaction(
                session, test_thought_id, "enhance", "To be deleted", "gpt-4"
            )
            session.commit()
            session.refresh(interaction)
            interaction_id = interaction.id
            
            # Delete the interaction
            success = self.repo.delete_interaction(session, interaction_id)
            session.commit()
            
            assert success is True
            
            # Verify it's deleted
            retrieved = self.repo.get_interaction_by_id(session, interaction_id)
            assert retrieved is None
    
    def test_delete_nonexistent_interaction(self, engine):
        """Test deleting a non-existent interaction"""
        with Session(engine) as session:
            success = self.repo.delete_interaction(session, 99999)
            assert success is False
    
    def test_delete_interactions_for_thought(self, engine):
        """Test deleting all interactions for a specific thought"""
        test_thought_id = self._setup_test_thought(engine)
        
        with Session(engine) as session:
            # Add multiple interactions
            self.repo.add_ai_interaction(session, test_thought_id, "enhance", "Enhanced", "gpt-4")
            self.repo.add_ai_interaction(session, test_thought_id, "critique", "Critique", "claude-3")
            self.repo.add_ai_interaction(session, test_thought_id, "summarize", "Summary", "gpt-3.5")
            session.commit()
            
            # Verify they exist
            interactions_before = self.repo.get_interactions_for_thought(session, test_thought_id)
            assert len(interactions_before) == 3
            
            # Delete all interactions for the thought
            deleted_count = self.repo.delete_interactions_for_thought(session, test_thought_id)
            session.commit()
            
            assert deleted_count == 3
            
            # Verify they're deleted
            interactions_after = self.repo.get_interactions_for_thought(session, test_thought_id)
            assert len(interactions_after) == 0
    
    def test_delete_interactions_for_nonexistent_thought(self, engine):
        """Test deleting interactions for non-existent thought"""
        with Session(engine) as session:
            deleted_count = self.repo.delete_interactions_for_thought(session, "nonexistent-id")
            assert deleted_count == 0
    
    def test_ai_interaction_foreign_key_relationship(self, engine):
        """Test that AI interactions properly reference thoughts"""
        test_thought_id = self._setup_test_thought(engine)
        
        with Session(engine) as session:
            # Add interaction
            interaction = self.repo.add_ai_interaction(
                session, test_thought_id, "enhance", "Enhanced thought", "gpt-4"
            )
            session.commit()
            
            # Verify the interaction references the correct thought
            assert interaction.thought_id == test_thought_id
            
            # Verify we can retrieve the interaction
            retrieved_interaction = self.repo.get_interaction_by_id(session, interaction.id)
            assert retrieved_interaction is not None
            assert retrieved_interaction.thought_id == test_thought_id
            
            # Clean up: delete interactions before deleting thought
            deleted_count = self.repo.delete_interactions_for_thought(session, test_thought_id)
            success = self.repo.delete_thought(session, test_thought_id)
            session.commit()
            
            assert deleted_count == 1
            assert success is True


class TestAIInteractionModel:
    """Test the AIInteraction model directly"""
    
    def test_ai_interaction_creation(self):
        """Test creating AIInteraction model instance"""
        interaction = AIInteraction(
            thought_id="test-thought-id",
            prompt_template="enhance",
            user_query="Make this better",
            response_text="Enhanced version of the thought",
            llm_model="gpt-4",
            llm_metadata='{"tokens": 100}'
        )
        
        assert interaction.thought_id == "test-thought-id"
        assert interaction.prompt_template == "enhance"
        assert interaction.user_query == "Make this better"
        assert interaction.response_text == "Enhanced version of the thought"
        assert interaction.llm_model == "gpt-4"
        assert interaction.llm_metadata == '{"tokens": 100}'
        assert isinstance(interaction.timestamp, datetime)
    
    def test_ai_interaction_optional_fields(self):
        """Test AIInteraction with optional fields as None"""
        interaction = AIInteraction(
            thought_id="test-thought-id",
            prompt_template="critique",
            response_text="Critical analysis",
            llm_model="claude-3"
        )
        
        assert interaction.user_query is None
        assert interaction.llm_metadata is None
        assert interaction.thought_id == "test-thought-id"
        assert interaction.prompt_template == "critique"
