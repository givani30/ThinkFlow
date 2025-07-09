"""
Legacy CLI module for backwards compatibility.

This module imports the new modular CLI structure to maintain compatibility
with existing imports.
"""

from .cli.main import app

__all__ = ['app']