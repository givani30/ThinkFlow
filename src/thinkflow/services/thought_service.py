"""
ThoughtService: Business logic layer for thought management.
Same interface for local/API implementations to enable seamless container transition.
"""
import time
from datetime import datetime, timedelta
from typing import List, Optional, Callable, Dict, Any
from sqlmodel import Session

from ..storage.repository import ThoughtRepository
from ..storage.models import Thought, AIInteraction
from .models import (
    DashboardData,
    ThoughtData, 
    AIInteractionData,
    ThoughtWithInteractions,
    SearchResult,
    SearchRequest,
    ThoughtUpdateRequest,
    ThoughtCreateRequest,
    DashboardStats
)


class ThoughtService:
    """Business logic layer - same interface for local/API implementations."""
    
    def __init__(self, session_factory):
        """Initialize with session factory for dependency injection."""
        self.session_factory = session_factory
        self.repository = ThoughtRepository()
    
    def _convert_thought(self, thought: Thought) -> ThoughtData:
        """Convert storage model to service model."""
        return ThoughtData(
            id=thought.id,
            content=thought.content,
            timestamp=thought.timestamp,
            source=thought.source,
            parent_id=thought.parent_id,
            device=thought.device,
            language=thought.language,
            confidence=thought.confidence,
            processing_time=thought.processing_time,
            word_count=thought.word_count,
            tags=thought.tags,
            thought_metadata=thought.thought_metadata,
            updated_at=thought.updated_at
        )
    
    def _convert_interaction(self, interaction: AIInteraction) -> AIInteractionData:
        """Convert storage model to service model."""
        return AIInteractionData(
            id=interaction.id,
            thought_id=interaction.thought_id,
            prompt_template=interaction.prompt_template,
            user_query=interaction.user_query,
            response_text=interaction.response_text,
            llm_model=interaction.llm_model,
            llm_metadata=interaction.llm_metadata,
            timestamp=interaction.timestamp
        )
    
    def _convert_repository_result(self, result: dict) -> ThoughtWithInteractions:
        """Convert repository result to service model."""
        thought_data = self._convert_thought(result['thought'])
        interactions_data = [
            self._convert_interaction(interaction) 
            for interaction in result['interactions']
        ]
        return ThoughtWithInteractions(thought=thought_data, interactions=interactions_data)
    
    def get_dashboard_data(self, limit: int = 100) -> DashboardData:
        """Get thoughts grouped by time periods for dashboard display."""
        with self.session_factory() as session:
            # Get recent thoughts with interactions
            thoughts_with_interactions = self.repository.get_thoughts_with_interactions(
                session, limit=limit
            )
            
            # Convert to service models
            thought_data = [
                self._convert_repository_result(result)
                for result in thoughts_with_interactions
            ]
            
            # Group by time periods
            return self._group_thoughts_by_time(thought_data)
    
    def _group_thoughts_by_time(self, thoughts: List[ThoughtWithInteractions]) -> DashboardData:
        """Group thoughts by time periods (today, yesterday, this week, older)."""
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday_start = today_start - timedelta(days=1)
        week_start = today_start - timedelta(days=7)
        
        today = []
        yesterday = []
        this_week = []
        older = []
        
        for thought_with_interactions in thoughts:
            thought_time = thought_with_interactions.thought.timestamp
            
            if thought_time >= today_start:
                today.append(thought_with_interactions)
            elif thought_time >= yesterday_start:
                yesterday.append(thought_with_interactions)
            elif thought_time >= week_start:
                this_week.append(thought_with_interactions)
            else:
                older.append(thought_with_interactions)
        
        return DashboardData(
            today=today,
            yesterday=yesterday,
            this_week=this_week,
            older=older,
            total_count=len(thoughts)
        )
    
    def search_thoughts(self, request: SearchRequest) -> SearchResult:
        """Search thoughts with performance tracking."""
        start_time = time.time()
        
        with self.session_factory() as session:
            # Search thoughts with interactions
            results = self.repository.search_thoughts_with_interactions(
                session, request.query
            )
            
            # Convert to service models
            thought_data = [
                self._convert_repository_result(result)
                for result in results[:request.limit]
            ]
            
            execution_time = (time.time() - start_time) * 1000  # Convert to ms
            
            return SearchResult(
                thoughts=thought_data,
                total_count=len(results),
                query=request.query,
                execution_time_ms=execution_time
            )
    
    def get_thought_by_id(self, thought_id: str) -> Optional[ThoughtWithInteractions]:
        """Get a specific thought with its interactions."""
        with self.session_factory() as session:
            thought = self.repository.get_thought_by_id(session, thought_id)
            if not thought:
                return None
            
            interactions = self.repository.get_interactions_for_thought(session, thought_id)
            
            # Convert to service model
            result = {
                'thought': thought,
                'interactions': list(interactions)
            }
            return self._convert_repository_result(result)
    
    def update_thought(self, thought_id: str, request: ThoughtUpdateRequest) -> bool:
        """Update thought content and optionally tags."""
        with self.session_factory() as session:
            success = self.repository.update_thought(session, thought_id, request.content)
            
            if success and request.tags is not None:
                # Update tags if provided
                thought = self.repository.get_thought_by_id(session, thought_id)
                if thought:
                    thought.tags = request.tags
                    thought.updated_at = datetime.now()
                    session.add(thought)
            
            session.commit()
            return success
    
    def delete_thought(self, thought_id: str) -> bool:
        """Delete a thought and its interactions."""
        with self.session_factory() as session:
            # Delete interactions first (foreign key constraint)
            self.repository.delete_interactions_for_thought(session, thought_id)
            
            # Delete the thought
            success = self.repository.delete_thought(session, thought_id)
            session.commit()
            return success
    
    def create_thought(self, request: ThoughtCreateRequest) -> ThoughtWithInteractions:
        """Create a new thought."""
        with self.session_factory() as session:
            thought = self.repository.add_thought(
                session=session,
                content=request.content,
                source=request.source,
                device=request.device,
                language=request.language,
                confidence=request.confidence,
                processing_time=request.processing_time,
                word_count=request.word_count
            )
            
            # Set additional fields
            thought.tags = request.tags
            thought.thought_metadata = request.thought_metadata
            session.add(thought)
            session.commit()
            session.refresh(thought)
            
            # Return as service model
            result = {
                'thought': thought,
                'interactions': []
            }
            return self._convert_repository_result(result)
    
    def get_dashboard_stats(self) -> DashboardStats:
        """Get dashboard statistics."""
        with self.session_factory() as session:
            all_thoughts = self.repository.get_all_thoughts(session)
            
            now = datetime.now()
            today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            yesterday_start = today_start - timedelta(days=1)
            week_start = today_start - timedelta(days=7)
            month_start = today_start - timedelta(days=30)
            
            thoughts_today = sum(1 for t in all_thoughts if t.timestamp >= today_start)
            thoughts_yesterday = sum(1 for t in all_thoughts 
                                   if yesterday_start <= t.timestamp < today_start)
            thoughts_this_week = sum(1 for t in all_thoughts if t.timestamp >= week_start)
            thoughts_this_month = sum(1 for t in all_thoughts if t.timestamp >= month_start)
            
            # Count by source
            sources = {}
            devices = {}
            languages = {}
            
            for thought in all_thoughts:
                sources[thought.source] = sources.get(thought.source, 0) + 1
                devices[thought.device] = devices.get(thought.device, 0) + 1
                if thought.language:
                    languages[thought.language] = languages.get(thought.language, 0) + 1
            
            return DashboardStats(
                total_thoughts=len(all_thoughts),
                thoughts_today=thoughts_today,
                thoughts_yesterday=thoughts_yesterday,
                thoughts_this_week=thoughts_this_week,
                thoughts_this_month=thoughts_this_month,
                sources=sources,
                devices=devices,
                languages=languages
            )
    
    def get_recent_thoughts(self, limit: int = 20) -> List[ThoughtWithInteractions]:
        """Get recent thoughts for quick access."""
        with self.session_factory() as session:
            results = self.repository.get_thoughts_with_interactions(session, limit=limit)
            return [
                self._convert_repository_result(result)
                for result in results
            ]
    
    def delete_multiple_thoughts(self, thought_ids: List[str]) -> Dict[str, bool]:
        """Delete multiple thoughts. Returns dict mapping thought_id to success status."""
        results = {}
        with self.session_factory() as session:
            for thought_id in thought_ids:
                # Delete interactions first
                self.repository.delete_interactions_for_thought(session, thought_id)
                # Delete thought
                results[thought_id] = self.repository.delete_thought(session, thought_id)
            
            session.commit()
            return results


# Async variants for API readiness (Week 2)
class AsyncThoughtService:
    """Async variant of ThoughtService for API integration."""
    
    def __init__(self, base_url: str):
        """Initialize with API base URL."""
        self.base_url = base_url
        # Will be implemented in Week 2 with httpx.AsyncClient
    
    async def get_dashboard_data(self, limit: int = 100) -> DashboardData:
        """Async version - will make HTTP calls in Week 2."""
        # Placeholder for Week 2 implementation
        raise NotImplementedError("API integration coming in Week 2")
    
    async def search_thoughts(self, request: SearchRequest) -> SearchResult:
        """Async search - will make HTTP calls in Week 2."""
        raise NotImplementedError("API integration coming in Week 2")
    
    async def get_thought_by_id(self, thought_id: str) -> Optional[ThoughtWithInteractions]:
        """Async get by ID - will make HTTP calls in Week 2."""
        raise NotImplementedError("API integration coming in Week 2")
    
    async def update_thought(self, thought_id: str, request: ThoughtUpdateRequest) -> bool:
        """Async update - will make HTTP calls in Week 2."""
        raise NotImplementedError("API integration coming in Week 2")
    
    async def delete_thought(self, thought_id: str) -> bool:
        """Async delete - will make HTTP calls in Week 2."""
        raise NotImplementedError("API integration coming in Week 2")