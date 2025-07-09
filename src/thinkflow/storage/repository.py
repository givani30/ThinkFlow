from sqlmodel import Session, select
from .models import Thought, AIInteraction
from collections.abc import Sequence
from typing import Optional

class ThoughtRepository:
    """Repository for managing Thought entities and their AI interactions with dependency injection."""
    
    def add_thought(self, session: Session, content: str, source: str, device: str = "desktop") -> Thought:
        """Adds a new thought to the given session."""
        thought = Thought(content=content, source=source, device=device)
        session.add(thought)
        # No commit or refresh here! The context manager will handle it.
        return thought
    
    def get_all_thoughts(self, session: Session) -> Sequence[Thought]:
        """Retrieves all thoughts from the database ordered by timestamp (newest first)."""
        return session.exec(
            select(Thought).order_by(Thought.timestamp.desc())
        ).all()
    
    def get_thoughts_with_interactions(self, session: Session, limit: int = 20) -> list[dict]:
        """Get thoughts with their AI interactions for display purposes."""
        thoughts = self.get_thoughts(session, limit)
        result = []
        
        for thought in thoughts:
            interactions = self.get_interactions_for_thought(session, thought.id)
            result.append({
                'thought': thought,
                'interactions': interactions
            })
        
        return result
    
    def search_thoughts_with_interactions(self, session: Session, query: str) -> list[dict]:
        """Search thoughts with their AI interactions for display purposes."""
        thoughts = self.search_thoughts(session, query)
        result = []
        
        for thought in thoughts:
            interactions = self.get_interactions_for_thought(session, thought.id)
            result.append({
                'thought': thought,
                'interactions': interactions
            })
        
        return result
    
    def get_today_thoughts_with_interactions(self, session: Session) -> list[dict]:
        """Get today's thoughts with their AI interactions."""
        from datetime import datetime
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        thoughts = session.exec(
            select(Thought)
            .where(Thought.timestamp >= today_start)
            .order_by(Thought.timestamp.desc())
        ).all()
        
        result = []
        for thought in thoughts:
            interactions = self.get_interactions_for_thought(session, thought.id)
            result.append({
                'thought': thought,
                'interactions': interactions
            })
        
        return result
    
    def get_thoughts(self, session: Session, limit: int = 20) -> Sequence[Thought]:
        """Retrieves thoughts with limit, ordered by timestamp (newest first)."""
        return session.exec(
            select(Thought).order_by(Thought.timestamp.desc()).limit(limit)
        ).all()
    
    def get_thought_by_id(self, session: Session, thought_id: str) -> Optional[Thought]:
        """Get a specific thought by ID."""
        return session.exec(
            select(Thought).where(Thought.id == thought_id)
        ).first()
    
    def search_thoughts(self, session: Session, query: str) -> Sequence[Thought]:
        """Search thoughts by content (case-insensitive)."""
        return session.exec(
            select(Thought)
            .where(Thought.content.ilike(f"%{query}%"))
            .order_by(Thought.timestamp.desc())
        ).all()
    
    def update_thought(self, session: Session, thought_id: str, new_content: str) -> bool:
        """Update thought content by ID. Returns True if successful."""
        thought = self.get_thought_by_id(session, thought_id)
        if thought:
            thought.content = new_content
            session.add(thought)
            # No commit or refresh here! The context manager will handle it.
            return True
        return False
    
    def delete_thought(self, session: Session, thought_id: str) -> bool:
        """Delete a thought by ID. Returns True if successful."""
        thought = self.get_thought_by_id(session, thought_id)
        if thought:
            session.delete(thought)
            # No commit here! The context manager will handle it.
            return True
        return False
    
    # AI Interaction methods
    def add_ai_interaction(self, session: Session, thought_id: str, prompt_template: str, 
                          response_text: str, llm_model: str, user_query: str | None = None, 
                          llm_metadata: str | None = None) -> AIInteraction:
        """Adds a new AI interaction to the given session."""
        interaction = AIInteraction(
            thought_id=thought_id,
            prompt_template=prompt_template,
            user_query=user_query,
            response_text=response_text,
            llm_model=llm_model,
            llm_metadata=llm_metadata
        )
        session.add(interaction)
        return interaction
    
    def get_interactions_for_thought(self, session: Session, thought_id: str) -> Sequence[AIInteraction]:
        """Get all AI interactions for a specific thought."""
        return session.exec(
            select(AIInteraction)
            .where(AIInteraction.thought_id == thought_id)
            .order_by(AIInteraction.timestamp.desc())
        ).all()
    
    def get_all_interactions(self, session: Session, limit: int = 50) -> Sequence[AIInteraction]:
        """Get all AI interactions, ordered by timestamp (newest first)."""
        return session.exec(
            select(AIInteraction)
            .order_by(AIInteraction.timestamp.desc())
            .limit(limit)
        ).all()
    
    def get_interaction_by_id(self, session: Session, interaction_id: int) -> Optional[AIInteraction]:
        """Get a specific AI interaction by ID."""
        return session.exec(
            select(AIInteraction).where(AIInteraction.id == interaction_id)
        ).first()
    
    def delete_interaction(self, session: Session, interaction_id: int) -> bool:
        """Delete an AI interaction by ID. Returns True if successful."""
        interaction = self.get_interaction_by_id(session, interaction_id)
        if interaction:
            session.delete(interaction)
            return True
        return False
    
    def delete_interactions_for_thought(self, session: Session, thought_id: str) -> int:
        """Delete all AI interactions for a thought. Returns count of deleted interactions."""
        interactions = self.get_interactions_for_thought(session, thought_id)
        count = len(interactions)
        for interaction in interactions:
            session.delete(interaction)
        return count

# Backward compatibility functions - can be removed after CLI refactoring is complete
def add_thought(session: Session, thought: Thought):
    """DEPRECATED: Use ThoughtRepository.add_thought() instead"""
    session.add(thought)
    session.commit()
    session.refresh(thought)
    return thought

def get_thoughts(session: Session, limit: int = 20) -> Sequence[Thought]:
    """DEPRECATED: Use ThoughtRepository.get_thoughts() instead"""
    return session.exec(select(Thought).limit(limit)).all()