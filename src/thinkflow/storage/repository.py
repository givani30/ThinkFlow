from sqlmodel import Session, select
from .models import Thought
from collections.abc import Sequence

def add_thought(session: Session, thought: Thought):
    session.add(thought)
    session.commit()
    session.refresh(thought)
    return thought

def get_thoughts(session: Session,limit:int=20)-> Sequence[Thought]:
    return session.exec(select(Thought).limit(limit)).all()