"""
Text capture provider for ThinkFlow.

Handles capturing thoughts from text input.
"""

from typing import Optional
from .base import BaseCaptureProvider, CaptureResult


class TextCaptureProvider(BaseCaptureProvider):
    """
    Text capture provider for direct text input.
    
    This is the simplest capture method where the user provides
    text content directly.
    """
    
    def __init__(self):
        super().__init__("text")
    
    def capture(
        self, 
        content: str,
        parent_id: Optional[str] = None,
        device: str = "desktop"
    ) -> CaptureResult:
        """
        Capture a thought from text input.
        
        Args:
            content: The text content of the thought
            parent_id: Optional parent thought ID
            device: Device identifier
            
        Returns:
            CaptureResult containing the captured thought
        """
        if not content or not content.strip():
            return self._create_error_result("Content cannot be empty")
        
        # Clean the content
        cleaned_content = content.strip()
        
        # Create the thought
        thought = self._create_thought(
            content=cleaned_content,
            parent_id=parent_id,
            device=device
        )
        
        # Create metadata
        metadata = {
            "input_length": len(content),
            "cleaned_length": len(cleaned_content),
            "capture_method": "direct_text"
        }
        
        return self._create_success_result(thought, metadata)