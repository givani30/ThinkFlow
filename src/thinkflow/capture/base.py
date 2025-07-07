"""
Base capture provider for ThinkFlow.

Defines the interface that all capture providers must implement.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass

from ..storage.models import Thought


@dataclass
class CaptureResult:
    """Result of a capture operation"""
    thought: Thought
    metadata: Dict[str, Any]
    success: bool
    error: Optional[str] = None


class BaseCaptureProvider(ABC):
    """
    Abstract base class for all capture providers.
    
    Each capture provider (text, voice, etc.) should inherit from this
    and implement the capture method.
    """
    
    def __init__(self, source_name: str):
        """
        Initialize the capture provider.
        
        Args:
            source_name: Identifier for this capture source (e.g., "text", "voice")
        """
        self.source_name = source_name
    
    @abstractmethod
    def capture(self, **kwargs) -> CaptureResult:
        """
        Capture a thought using this provider's method.
        
        Args:
            **kwargs: Provider-specific arguments
            
        Returns:
            CaptureResult containing the captured thought and metadata
        """
        pass
    
    def _create_thought(
        self, 
        content: str, 
        parent_id: Optional[str] = None,
        device: str = "desktop"
    ) -> Thought:
        """
        Helper method to create a Thought object.
        
        Args:
            content: The thought content
            parent_id: Optional parent thought ID
            device: Device identifier
            
        Returns:
            Thought object
        """
        return Thought(
            content=content,
            source=self.source_name,
            parent_id=parent_id,
            device=device,
            timestamp=datetime.now()
        )
    
    def _create_success_result(
        self, 
        thought: Thought, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> CaptureResult:
        """
        Helper method to create a successful capture result.
        
        Args:
            thought: The captured thought
            metadata: Additional metadata about the capture
            
        Returns:
            CaptureResult indicating success
        """
        return CaptureResult(
            thought=thought,
            metadata=metadata or {},
            success=True
        )
    
    def _create_error_result(
        self, 
        error: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> CaptureResult:
        """
        Helper method to create an error capture result.
        
        Args:
            error: Error description
            metadata: Additional metadata about the failed capture
            
        Returns:
            CaptureResult indicating failure
        """
        # Create empty thought for error case
        empty_thought = Thought(
            content="",
            source=self.source_name,
            timestamp=datetime.now()
        )
        
        return CaptureResult(
            thought=empty_thought,
            metadata=metadata or {},
            success=False,
            error=error
        )
    
    @property
    def name(self) -> str:
        """Get the name of this capture provider"""
        return self.source_name
    
    def __str__(self) -> str:
        return f"{self.__class__.__name__}(source='{self.source_name}')"