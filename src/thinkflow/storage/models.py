from sqlmodel import Index, SQLModel, Field
from datetime import datetime
import uuid


class Thought(SQLModel, table=True, extend_existing=True):
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    source: str
    parent_id: str | None = None
    device: str = "desktop"


class AIInteraction(SQLModel, table=True, extend_existing=True):
        # This is the correct, standard approach for composite indexes
    __table_args__ = (
        Index("idx_thought_interactions", "thought_id", "timestamp"),
    )

    id: int = Field(primary_key=True, default=None)
    thought_id: str = Field(foreign_key="thought.id")
    prompt_template: str  # 'enhance', 'critique', 'custom_question', etc.
    user_query: str | None = None  # The custom text prompt from the user, if any
    response_text: str
    llm_model: str
    llm_metadata: str | None = None  # JSON blob for cost, tokens, etc.
    timestamp: datetime = Field(default_factory=datetime.now)
