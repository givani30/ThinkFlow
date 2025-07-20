"""
Pydantic models for service layer API contracts.
These models ensure type safety across local/API boundaries.
"""
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional, Dict, Any
from ..storage.models import Thought, AIInteraction


class ThoughtData(BaseModel):
    """Thought data transfer object for API contracts."""
    id: str
    content: str
    timestamp: datetime
    source: str
    parent_id: Optional[str] = None
    device: str = "desktop"
    language: Optional[str] = None
    confidence: Optional[float] = None
    processing_time: Optional[float] = None
    word_count: Optional[int] = None
    tags: List[str] = []
    thought_metadata: Dict[str, Any] = {}
    updated_at: datetime

    @classmethod
    def from_thought(cls, thought: Thought) -> "ThoughtData":
        """Create ThoughtData from SQLModel Thought."""
        return cls(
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


class AIInteractionData(BaseModel):
    """AI interaction data transfer object."""
    id: int
    thought_id: str
    prompt_template: str
    user_query: Optional[str] = None
    response_text: str
    llm_model: str
    llm_metadata: Optional[str] = None
    timestamp: datetime

    @classmethod
    def from_interaction(cls, interaction: AIInteraction) -> "AIInteractionData":
        """Create AIInteractionData from SQLModel AIInteraction."""
        return cls(
            id=interaction.id,
            thought_id=interaction.thought_id,
            prompt_template=interaction.prompt_template,
            user_query=interaction.user_query,
            response_text=interaction.response_text,
            llm_model=interaction.llm_model,
            llm_metadata=interaction.llm_metadata,
            timestamp=interaction.timestamp
        )


class ThoughtWithInteractions(BaseModel):
    """Thought with its associated AI interactions."""
    thought: ThoughtData
    interactions: List[AIInteractionData] = []

    @classmethod
    def from_repository_result(cls, result: dict) -> "ThoughtWithInteractions":
        """Create from repository result dict."""
        thought_data = ThoughtData.from_thought(result['thought'])
        interactions_data = [
            AIInteractionData.from_interaction(interaction) 
            for interaction in result['interactions']
        ]
        return cls(thought=thought_data, interactions=interactions_data)


class DashboardData(BaseModel):
    """Dashboard data grouped by time periods."""
    today: List[ThoughtWithInteractions] = []
    yesterday: List[ThoughtWithInteractions] = []
    this_week: List[ThoughtWithInteractions] = []
    older: List[ThoughtWithInteractions] = []
    total_count: int = 0
    search_count: Optional[int] = None


class SearchRequest(BaseModel):
    """Search request parameters."""
    query: str
    limit: int = 50
    filters: Optional[Dict[str, Any]] = None


class SearchResult(BaseModel):
    """Search results with metadata."""
    thoughts: List[ThoughtWithInteractions]
    total_count: int
    query: str
    execution_time_ms: float


class ThoughtUpdateRequest(BaseModel):
    """Request to update a thought."""
    content: str
    tags: Optional[List[str]] = None


class ThoughtCreateRequest(BaseModel):
    """Request to create a new thought."""
    content: str
    source: str = "dashboard"
    device: str = "desktop"
    language: Optional[str] = None
    confidence: Optional[float] = None
    processing_time: Optional[float] = None
    word_count: Optional[int] = None
    tags: List[str] = []
    thought_metadata: Dict[str, Any] = {}


class DashboardStats(BaseModel):
    """Dashboard statistics."""
    total_thoughts: int
    thoughts_today: int
    thoughts_yesterday: int
    thoughts_this_week: int
    thoughts_this_month: int
    sources: Dict[str, int]  # source -> count mapping
    devices: Dict[str, int]  # device -> count mapping
    languages: Dict[str, int]  # language -> count mapping