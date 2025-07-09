import pytest
from sqlmodel import SQLModel, create_engine

@pytest.fixture(scope="function")
def engine():
    """Create a fresh in-memory database for each test"""
    engine = create_engine("sqlite:///:memory:")
    SQLModel.metadata.create_all(engine)
    return engine
