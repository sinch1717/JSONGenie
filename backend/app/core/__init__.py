"""
Core module for JSONGenie v2
Contains configuration, events, and WebSocket management
"""

from .config import settings
from .events import EventType, EventManager
from .websocket_manager import WebSocketManager

__all__ = [
    'settings',
    'EventType',
    'EventManager',
    'WebSocketManager'
]