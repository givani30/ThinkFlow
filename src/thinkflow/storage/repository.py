from sqlmodel import Session, select
from .models import Thought, AIInteraction
from collections.abc import Sequence
from typing import Optional
from collections import defaultdict
from datetime import datetime

class ThoughtRepository:
    """Repository for managing Thought entities and their AI interactions with dependency injection."""
    
    def add_thought(self, session: Session, content: str, source: str, device: str = "desktop",
                   language: Optional[str] = None, confidence: Optional[float] = None,
                   processing_time: Optional[float] = None, word_count: Optional[int] = None) -> Thought:
        """Adds a new thought to the given session."""
        thought = Thought(
            content=content, 
            source=source, 
            device=device,
            language=language,
            confidence=confidence,
            processing_time=processing_time,
            word_count=word_count
        )
        session.add(thought)
        # No commit or refresh here! The context manager will handle it.
        return thought
    
    def get_all_thoughts(self, session: Session) -> Sequence[Thought]:
        """Retrieves all thoughts from the database ordered by timestamp (newest first)."""
        return session.exec(
            select(Thought).order_by(Thought.timestamp.desc())
        ).all()
    
    def _build_thoughts_with_interactions_query(self, session: Session, where_clause=None, limit=None):
        """Build the base query for thoughts with interactions to avoid N+1."""
        query = (
            select(Thought, AIInteraction)
            .outerjoin(AIInteraction, Thought.id == AIInteraction.thought_id)
        )
        
        if where_clause is not None:
            query = query.where(where_clause)
        
        # Always order chronologically (oldest first, most recent last)
        query = query.order_by(Thought.timestamp.asc(), AIInteraction.timestamp.desc())
        
        if limit:
            query = query.limit(limit * 10)  # Fetch more rows to account for multiple interactions per thought
        
        return query

    def _group_thoughts_and_interactions(self, results, limit=None):
        """Group query results by thought and return structured data."""
        thoughts_map = {}
        interactions_map = defaultdict(list)
        
        for thought, interaction in results:
            if thought.id not in thoughts_map:
                thoughts_map[thought.id] = thought
            if interaction:
                interactions_map[thought.id].append(interaction)
        
        # Return thoughts with their interactions (chronological order maintained)
        result = []
        thought_ids = list(thoughts_map.keys())
        if limit:
            thought_ids = thought_ids[:limit]
            
        for thought_id in thought_ids:
            thought = thoughts_map[thought_id]
            interactions = interactions_map[thought_id]
            result.append({
                'thought': thought,
                'interactions': interactions
            })
        
        return result

    def get_thoughts_with_interactions(self, session: Session, limit: int = 20) -> list[dict]:
        """Get thoughts with their AI interactions for display purposes."""
        query = self._build_thoughts_with_interactions_query(session, limit=limit)
        results = session.exec(query).all()
        return self._group_thoughts_and_interactions(results, limit)
    
    def search_thoughts_with_interactions(self, session: Session, query: str) -> list[dict]:
        """Search thoughts with their AI interactions for display purposes."""
        where_clause = Thought.content.ilike(f"%{query}%")
        search_query = self._build_thoughts_with_interactions_query(session, where_clause=where_clause)
        results = session.exec(search_query).all()
        return self._group_thoughts_and_interactions(results)
    
    def get_today_thoughts_with_interactions(self, session: Session) -> list[dict]:
        """Get today's thoughts with their AI interactions."""
        from datetime import datetime
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        where_clause = Thought.timestamp >= today_start
        query = self._build_thoughts_with_interactions_query(session, where_clause=where_clause)
        results = session.exec(query).all()
        return self._group_thoughts_and_interactions(results)
    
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
    
    def delete_multiple_thoughts(self, session: Session, thought_ids: list[str]) -> dict[str, bool]:
        """Delete multiple thoughts by ID. Returns dict mapping thought_id to success status."""
        results = {}
        for thought_id in thought_ids:
            results[thought_id] = self.delete_thought(session, thought_id)
        return results
    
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
    
    # Date-based query methods for export functionality
    def get_thoughts_by_date_range(self, session: Session, start_date: datetime, end_date: datetime) -> Sequence[Thought]:
        """Get thoughts within a specific date range."""
        return session.exec(
            select(Thought)
            .where(Thought.timestamp >= start_date)
            .where(Thought.timestamp <= end_date)
            .order_by(Thought.timestamp.asc())
        ).all()
    
    def get_thoughts_by_date(self, session: Session, date: datetime) -> Sequence[Thought]:
        """Get thoughts for a specific date (day)."""
        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = date.replace(hour=23, minute=59, second=59, microsecond=999999)
        return self.get_thoughts_by_date_range(session, start_of_day, end_of_day)
    
    def get_thoughts_last_n_days(self, session: Session, days: int) -> Sequence[Thought]:
        """Get thoughts from the last N days."""
        from datetime import timedelta
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        return self.get_thoughts_by_date_range(session, start_date, end_date)

