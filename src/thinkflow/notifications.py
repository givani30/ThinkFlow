"""
Notification system for ThinkFlow background enhancements.

This module handles cross-platform system notifications for background
transcription enhancements and other daemon events.
"""

import logging
from typing import Optional
from plyer import notification

from .config import get_config

logger = logging.getLogger(__name__)


def show_enhancement_notification(
    original_text: str,
    enhanced_text: str,
    processing_time: Optional[float] = None
) -> bool:
    """
    Show system notification for transcription enhancement.
    
    Args:
        original_text: Original transcription from live model
        enhanced_text: Enhanced transcription from standard model
        processing_time: Time taken for enhancement (optional)
        
    Returns:
        True if notification was sent successfully, False otherwise
    """
    config = get_config()
    
    # Check if notifications are enabled
    if not config.daemon.enable_enhancement_notifications:
        logger.debug("Enhancement notifications disabled")
        return False
    
    # Only notify if there's a meaningful improvement
    if original_text.strip() == enhanced_text.strip():
        logger.debug("No improvement in enhanced transcription, skipping notification")
        return False
    
    try:
        # Prepare notification content
        title = "🎯 ThinkFlow - Enhanced Transcription"
        
        if config.daemon.show_improvement_preview:
            # Show preview of enhanced text
            preview = enhanced_text[:80] + "..." if len(enhanced_text) > 80 else enhanced_text
            if processing_time:
                message = f"Improved in {processing_time:.1f}s: {preview}"
            else:
                message = f"Improved: {preview}"
        else:
            # Simple notification without preview
            if processing_time:
                message = f"Transcription enhanced in {processing_time:.1f}s"
            else:
                message = "Transcription enhanced with better quality"
        
        # Send notification
        notification.notify(
            title=title,
            message=message,
            app_name="ThinkFlow",
            timeout=config.daemon.notification_timeout
        )
        
        logger.info(f"Enhancement notification sent: {len(enhanced_text)} chars")
        return True
        
    except Exception as e:
        logger.warning(f"Failed to send enhancement notification: {e}")
        return False


def show_daemon_notification(
    title: str,
    message: str,
    timeout: Optional[int] = None
) -> bool:
    """
    Show a general daemon notification.
    
    Args:
        title: Notification title
        message: Notification message
        timeout: Timeout in seconds (uses config default if not provided)
        
    Returns:
        True if notification was sent successfully, False otherwise
    """
    config = get_config()
    
    # Use config timeout if not provided
    if timeout is None:
        timeout = config.daemon.notification_timeout
    
    try:
        notification.notify(
            title=f"🎤 ThinkFlow - {title}",
            message=message,
            app_name="ThinkFlow",
            timeout=timeout
        )
        
        logger.debug(f"Daemon notification sent: {title}")
        return True
        
    except Exception as e:
        logger.warning(f"Failed to send daemon notification: {e}")
        return False


def show_model_loaded_notification(model_name: str, model_type: str = "live") -> bool:
    """
    Show notification when a model is loaded.
    
    Args:
        model_name: Name of the loaded model
        model_type: Type of model (live/standard)
        
    Returns:
        True if notification was sent successfully, False otherwise
    """
    emoji = "⚡" if model_type == "live" else "🔧"
    title = f"{emoji} Model Loaded"
    message = f"{model_type.title()} model '{model_name}' ready"
    
    return show_daemon_notification(title, message, timeout=3)


def show_memory_cleanup_notification(freed_memory_mb: float) -> bool:
    """
    Show notification when memory is cleaned up.
    
    Args:
        freed_memory_mb: Amount of memory freed in MB
        
    Returns:
        True if notification was sent successfully, False otherwise
    """
    title = "🧹 Memory Cleanup"
    message = f"Freed {freed_memory_mb:.0f} MB of memory"
    
    return show_daemon_notification(title, message, timeout=3)


def test_notifications() -> bool:
    """
    Test the notification system.
    
    Returns:
        True if test notification was sent successfully, False otherwise
    """
    return show_daemon_notification(
        "Test Notification",
        "ThinkFlow notification system is working!",
        timeout=5
    )