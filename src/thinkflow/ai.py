"""
AI integration module for ThinkFlow.
Provides simple CLI LLM wrapper for MVP implementation.
"""

import subprocess
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def get_ai_response(prompt: str, provider: str = 'gemini') -> Optional[str]:
    """
    Get AI response using CLI LLM tools.
    
    Args:
        prompt: The prompt to send to the AI
        provider: CLI tool name ('gemini', 'claude', 'gpt', etc.)
    
    Returns:
        AI response text or None if failed
    """
    try:
        result = subprocess.run(
            [provider, '-p', prompt],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            logger.error(f"AI command failed: {result.stderr}")
            return None
            
    except subprocess.TimeoutExpired:
        logger.error(f"AI command timed out after 30 seconds")
        return None
    except FileNotFoundError:
        logger.error(f"CLI tool '{provider}' not found")
        return None
    except Exception as e:
        logger.error(f"Unexpected error calling AI: {e}")
        return None


def summarize_thought(content: str, provider: str = 'gemini') -> Optional[str]:
    """
    Summarize a thought using AI.
    
    Args:
        content: The thought content to summarize
        provider: CLI tool name
    
    Returns:
        Summary text or None if failed
    """
    prompt = f"Summarize this thought in 1-2 sentences: {content}"
    return get_ai_response(prompt, provider)


def enhance_thought(content: str, provider: str = 'gemini') -> Optional[str]:
    """
    Enhance a thought with AI suggestions.
    
    Args:
        content: The thought content to enhance
        provider: CLI tool name
    
    Returns:
        Enhanced thought or None if failed
    """
    prompt = f"Enhance this thought with actionable suggestions: {content}"
    return get_ai_response(prompt, provider)