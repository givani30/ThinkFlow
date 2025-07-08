#!/usr/bin/env python3
"""
Quick test script for AI integration MVP.
"""

import sys
sys.path.insert(0, 'src')

from thinkflow.ai import get_ai_response, summarize_thought, enhance_thought

def test_ai_integration():
    """Test the AI integration with a simple prompt."""
    
    # Test basic AI response
    print("Testing basic AI response...")
    response = get_ai_response("What is 2+2?", provider='gemini')
    if response:
        print(f"✓ Basic test: {response}")
    else:
        print("✗ Basic test failed")
    
    # Test thought summarization
    print("\nTesting thought summarization...")
    thought = "I need to remember to buy groceries tomorrow, especially milk and eggs because we're running low. Also should pick up some bread and maybe some fruit for the week."
    summary = summarize_thought(thought)
    if summary:
        print(f"✓ Summary: {summary}")
    else:
        print("✗ Summary failed")
    
    # Test thought enhancement
    print("\nTesting thought enhancement...")
    simple_thought = "I should exercise more"
    enhanced = enhance_thought(simple_thought)
    if enhanced:
        print(f"✓ Enhanced: {enhanced}")
    else:
        print("✗ Enhancement failed")

if __name__ == "__main__":
    test_ai_integration()