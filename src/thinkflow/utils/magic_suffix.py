"""
Magic suffix detection and handling for ThinkFlow.
"""

import re
from typing import Tuple
from rich.console import Console
from sqlmodel import Session

from thinkflow.storage.models import Thought
from thinkflow.storage.repository import ThoughtRepository

console = Console()

# Magic suffix patterns for AI triggering
MAGIC_SUFFIX_PATTERNS = [
    r'\?\?$',                    # Original ?? suffix
    r'\bquestion\b\s*\.?$',      # English: "question" at end
    r'\bvraag\b\s*\.?$',         # Dutch: "vraag" at end  
    r'\bpregunta\b\s*\.?$',      # Spanish: "pregunta" at end
    r'\bfrage\b\s*\.?$',         # German: "frage" at end
    r'\bquestion\b\s*$',         # English: "question" without punctuation
    r'\bvraag\b\s*$',            # Dutch: "vraag" without punctuation
    r'\bpregunta\b\s*$',         # Spanish: "pregunta" without punctuation
    r'\bfrage\b\s*$',            # German: "frage" without punctuation
]


def detect_magic_suffix(content: str) -> Tuple[bool, str]:
    """
    Detect if content contains a magic suffix that triggers AI processing.
    
    Args:
        content: The input content to check
        
    Returns:
        Tuple of (has_magic_suffix, cleaned_content)
        - has_magic_suffix: True if magic suffix detected
        - cleaned_content: Content with magic suffix removed and cleaned
    """
    if not content or not content.strip():
        return False, content
    
    # Check each pattern (case-insensitive)
    for pattern in MAGIC_SUFFIX_PATTERNS:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            # Remove the matched suffix and clean up
            cleaned = content[:match.start()].strip()
            
            # Remove trailing punctuation that might be left behind
            cleaned = re.sub(r'[,\s]+$', '', cleaned)
            
            return True, cleaned
    
    return False, content


def get_supported_magic_suffixes() -> list[str]:
    """
    Get a list of supported magic suffixes for documentation/help.
    
    Returns:
        List of example magic suffixes
    """
    return [
        "??",
        "question",
        "vraag",
        "pregunta", 
        "frage"
    ]


def format_magic_suffix_help() -> str:
    """
    Format help text about magic suffixes.
    
    Returns:
        Formatted help string
    """
    suffixes = get_supported_magic_suffixes()
    suffix_list = ", ".join(f"'{suffix}'" for suffix in suffixes)
    
    return f"""Magic suffixes trigger automatic AI processing:
    
Supported triggers: {suffix_list}
    
Examples:
  thinkflow capture "How does machine learning work??"
  thinkflow voice "What is the weather like today question"
  thinkflow live "Wat is de hoofdstad van Frankrijk vraag"
  
The suffix will be removed from the saved thought, and AI processing will be triggered automatically."""


def handle_ai_interaction(session: Session, thought_repo: ThoughtRepository, thought: Thought, cleaned_content: str, source_type: str) -> None:
    """
    Handle AI interaction for a thought with magic suffix.
    
    Args:
        session: Database session
        thought_repo: ThoughtRepository instance
        thought: The saved thought object
        cleaned_content: Content without magic suffix
        source_type: Type of capture source (for logging)
    """
    try:
        from ..ai import get_ai_response
        
        # Call AI with default preset
        ai_response = get_ai_response(cleaned_content, preset='default')
        
        if ai_response:
            # Save AI response to ai_interactions table
            thought_repo.add_ai_interaction(
                session,
                thought_id=thought.id,
                prompt_template='default',
                response_text=ai_response,
                llm_model='gemini',  # Default provider
                user_query=None,
                llm_metadata=None
            )
            console.print("🤖 AI response generated and saved")
            console.print(f"[dim]AI: {ai_response[:100]}{'...' if len(ai_response) > 100 else ''}[/dim]")
        else:
            console.print(f"[yellow]⚠️  AI response failed - {source_type} thought saved without AI interaction[/yellow]")
            
    except ImportError:
        console.print(f"[yellow]⚠️  AI module not available - {source_type} thought saved without AI interaction[/yellow]")
    except Exception as ai_error:
        console.print(f"[yellow]⚠️  AI interaction failed: {ai_error}[/yellow]")
        console.print(f"[yellow]{source_type} thought saved successfully without AI interaction[/yellow]")