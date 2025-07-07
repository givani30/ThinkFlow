#!/usr/bin/env python3
"""Test database implementation"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from thinkflow.database import init_db, get_session
from thinkflow.storage.models import Thought
from thinkflow.storage.repository import add_thought, get_thoughts

def test_database():
    """Test database operations"""
    print("🧪 Testing database implementation...")
    
    # Initialize database
    print("📦 Initializing database...")
    init_db()
    
    # Test session creation
    print("🔌 Testing session creation...")
    try:
        session_gen = get_session()
        session = next(session_gen)
        print("✅ Session created successfully")
        session.close()
    except Exception as e:
        print(f"❌ Session creation failed: {e}")
        return False
    
    # Test thought creation
    print("💭 Testing thought creation...")
    try:
        with next(get_session()) as session:
            thought = Thought(
                content="Test thought",
                source="test"
            )
            saved_thought = add_thought(session, thought)
            print(f"✅ Thought created with ID: {saved_thought.id}")
            
            # Test retrieval
            thoughts = get_thoughts(session)
            print(f"✅ Retrieved {len(thoughts)} thoughts")
            
            if thoughts:
                print(f"   First thought: {thoughts[0].content}")
                
    except Exception as e:
        print(f"❌ Thought operations failed: {e}")
        return False
    
    print("🎉 All tests passed!")
    return True

if __name__ == "__main__":
    test_database()