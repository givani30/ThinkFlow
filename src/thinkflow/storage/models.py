from sqlmodel import Index, SQLModel, Field
from datetime import datetime
import uuid
import sqlalchemy as sa
from typing import Dict, List, Any


class Thought(SQLModel, table=True):
    __table_args__ = {'extend_existing': True}
    
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    source: str
    parent_id: str | None = None
    device: str = "desktop"
    
    # New fields for enhanced functionality
    language: str | None = None
    confidence: float | None = None
    processing_time: float | None = None
    word_count: int | None = None
    tags: List[str] = Field(default_factory=list, sa_column=sa.Column(sa.JSON))
    thought_metadata: Dict[str, Any] = Field(default_factory=dict, sa_column=sa.Column(sa.JSON))
    updated_at: datetime = Field(default_factory=datetime.now, sa_column=sa.Column(sa.DateTime, default=datetime.now, onupdate=datetime.now))


class AIInteraction(SQLModel, table=True):
    # This is the correct, standard approach for composite indexes and extending existing tables
    __table_args__ = (
        Index("idx_thought_interactions", "thought_id", "timestamp"),
        {'extend_existing': True}
    )

    id: int = Field(primary_key=True, default=None)
    thought_id: str = Field(foreign_key="thought.id")
    prompt_template: str  # 'enhance', 'critique', 'custom_question', etc.
    user_query: str | None = None  # The custom text prompt from the user, if any
    response_text: str
    llm_model: str
    llm_metadata: str | None = None  # JSON blob for cost, tokens, etc.
    timestamp: datetime = Field(default_factory=datetime.now)
