"""
ThinkFlow Capture Module

Provides different methods for capturing thoughts including text and voice.
"""

from .base import BaseCaptureProvider
from .text import TextCaptureProvider
from .voice import VoiceCaptureProvider

__all__ = [
    "BaseCaptureProvider",
    "TextCaptureProvider", 
    "VoiceCaptureProvider"
]