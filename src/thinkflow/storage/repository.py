from sqlmodel import Session, select
from .models import Thought
from collections.abc import Sequence
from typing import Optional

class ThoughtRepository:
    """Repository for managing Thought entities with dependency injection."""
    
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