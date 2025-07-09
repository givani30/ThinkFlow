"""
AI integration module for ThinkFlow.
Provides simple CLI LLM wrapper for MVP implementation with prompt presets.
"""

import subprocess
import logging

logger = logging.getLogger(__name__)


# Prompt preset templates
PROMPT_PRESETS = {
    'enhance': {
        'template': "Enhance this thought with actionable suggestions and expand on the key ideas: {content}",
        'description': "Enhance a thought with AI suggestions and actionable items"
    },
    'critique': {
        'template': "Provide constructive criticism and identify potential issues or improvements for this thought: {content}",
        'description': "Critique a thought and suggest improvements"
    },
    'summarize': {
        'template': "Summarize this thought in 1-2 sentences, capturing the main idea: {content}",
        'description': "Summarize a thought concisely"
    },
    'default': {
        'template': "{content}",
        'description': "Pass content directly without modification"
    }
}


def get_preset_names() -> list[str]:
    """Get list of available preset names."""
    return list(PROMPT_PRESETS.keys())


def get_preset_description(preset_name: str) -> str | None:
    """Get description for a specific preset."""
    preset = PROMPT_PRESETS.get(preset_name)
    return preset['description'] if preset else None


def get_ai_response(content: str, provider: str = 'gemini', preset: str = 'default') -> str | None:
    """
    Get AI response using CLI LLM tools with preset support.
    
    Args:
        content: The content to process (will be formatted with preset template)
        provider: CLI tool name ('gemini', 'claude', 'gpt', etc.)
        preset: Name of the preset to use for formatting the prompt
    
    Returns:
        AI response text or None if failed
    """
    # Get the preset configuration
    preset_config = PROMPT_PRESETS.get(preset)
    if not preset_config:
        logger.error("Unknown preset: %s", preset)
        return None
    
    # Format the content with the preset template
    try:
        prompt = preset_config['template'].format(content=content)
    except KeyError as e:
        logger.error("Preset template formatting error: %s", e)
        return None
    
    # Execute the AI command
    try:
        result = subprocess.run(
            [provider, '-m', 'gemini-2.5-flash', '-p', prompt],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            logger.error("AI command failed: %s", result.stderr)
            return None
            
    except subprocess.TimeoutExpired:
        logger.error("AI command timed out after 30 seconds")
        return None
    except FileNotFoundError:
        logger.error("CLI tool '%s' not found", provider)
        return None
    except Exception as e:
        logger.error("Unexpected error calling AI: %s", e)
        return None


def summarize_thought(content: str, provider: str = 'gemini') -> str | None:
    """
    Summarize a thought using AI.
    
    Args:
        content: The thought content to summarize
        provider: CLI tool name
    
    Returns:
        Summary text or None if failed
    """
    return get_ai_response(content, provider, 'summarize')


def enhance_thought(content: str, provider: str = 'gemini') -> str | None:
    """
    Enhance a thought with AI suggestions.
    
    Args:
        content: The thought content to enhance
        provider: CLI tool name
    
    Returns:
        Enhanced thought or None if failed
    """
    return get_ai_response(content, provider, 'enhance')


def critique_thought(content: str, provider: str = 'gemini') -> str | None:
    """
    Critique a thought and suggest improvements.
    
    Args:
        content: The thought content to critique
        provider: CLI tool name
    
    Returns:
        Critique text or None if failed
    """
    return get_ai_response(content, provider, 'critique')