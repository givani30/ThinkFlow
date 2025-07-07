from sqlmodel import SQLModel, Field
from datetime import datetime

import uuid

class Thought(SQLModel, table=True, extend_existing=True):
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    source: str
    parent_id: None|str = None
    device: str = "desktop"
