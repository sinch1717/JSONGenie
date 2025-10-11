"""
Event types and event manager for JSONGenie v2
Handles event creation, emission, and management
"""

from enum import Enum
from typing import Any, Dict, Optional, Callable, List
from datetime import datetime
from pydantic import BaseModel, Field
import asyncio
import json


class EventType(str, Enum):
    """Event types for WebSocket communication"""
    
    # Connection events
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    
    # File events
    FILE_UPLOADED = "file_uploaded"
    FILE_DELETED = "file_deleted"
    FILE_CHANGE_DETECTED = "file_change_detected"
    FILE_WATCHED = "file_watched"
    
    # Transformation events
    JOLT_GENERATION_STARTED = "jolt_generation_started"
    JOLT_GENERATED = "jolt_generated"
    JOLT_GENERATION_FAILED = "jolt_generation_failed"
    JOLT_VALIDATED = "jolt_validated"
    JOLT_VALIDATION_FAILED = "jolt_validation_failed"
    
    TRANSFORMATION_STARTED = "transformation_started"
    TRANSFORMATION_COMPLETE = "transformation_complete"
    TRANSFORMATION_FAILED = "transformation_failed"
    
    # Change detection events
    CHANGE_DETECTED = "change_detected"
    CHANGE_ANALYZED = "change_analyzed"
    CHANGE_CLASSIFIED = "change_classified"
    
    # Agent events
    AGENT_STARTED = "agent_started"
    AGENT_STOPPED = "agent_stopped"
    AGENT_DECISION = "agent_decision"
    AUTO_UPDATE_TRIGGERED = "auto_update_triggered"
    APPROVAL_REQUIRED = "approval_required"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"
    
    # Progress events
    PROGRESS = "progress"
    STATUS_UPDATE = "status_update"
    
    # Analysis events
    ANALYSIS_STARTED = "analysis_started"
    ANALYSIS_COMPLETE = "analysis_complete"
    ANALYSIS_FAILED = "analysis_failed"


class Event(BaseModel):
    """Event model for structured event data"""
    
    type: EventType
    data: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def to_json(self) -> str:
        """Convert event to JSON string"""
        return self.model_dump_json()
    
    def to_dict(self) -> dict:
        """Convert event to dictionary"""
        return self.model_dump()


class EventManager:
    """Manages event creation, emission, and subscription"""
    
    def __init__(self):
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._event_history: List[Event] = []
        self._max_history_size = 1000
    
    def subscribe(self, event_type: EventType, callback: Callable) -> None:
        """
        Subscribe to an event type
        
        Args:
            event_type: Type of event to subscribe to
            callback: Async function to call when event occurs
        """
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        
        self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: EventType, callback: Callable) -> None:
        """
        Unsubscribe from an event type
        
        Args:
            event_type: Type of event to unsubscribe from
            callback: Callback function to remove
        """
        if event_type in self._subscribers:
            self._subscribers[event_type] = [
                cb for cb in self._subscribers[event_type] if cb != callback
            ]
    
    async def emit(
        self,
        event_type: EventType,
        data: Dict[str, Any],
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Event:
        """
        Emit an event to all subscribers
        
        Args:
            event_type: Type of event to emit
            data: Event data
            session_id: Optional session ID
            user_id: Optional user ID
            metadata: Optional metadata
            
        Returns:
            Created Event object
        """
        event = Event(
            type=event_type,
            data=data,
            session_id=session_id,
            user_id=user_id,
            metadata=metadata or {}
        )
        
        # Add to history
        self._add_to_history(event)
        
        # Call all subscribers
        if event_type in self._subscribers:
            tasks = []
            for callback in self._subscribers[event_type]:
                tasks.append(asyncio.create_task(callback(event)))
            
            # Wait for all callbacks to complete
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
        
        return event
    
    def _add_to_history(self, event: Event) -> None:
        """Add event to history, maintaining max size"""
        self._event_history.append(event)
        
        # Trim history if too large
        if len(self._event_history) > self._max_history_size:
            self._event_history = self._event_history[-self._max_history_size:]
    
    def get_history(
        self,
        event_type: Optional[EventType] = None,
        limit: int = 100,
        session_id: Optional[str] = None
    ) -> List[Event]:
        """
        Get event history
        
        Args:
            event_type: Optional filter by event type
            limit: Maximum number of events to return
            session_id: Optional filter by session ID
            
        Returns:
            List of Event objects
        """
        events = self._event_history
        
        # Filter by event type
        if event_type:
            events = [e for e in events if e.type == event_type]
        
        # Filter by session ID
        if session_id:
            events = [e for e in events if e.session_id == session_id]
        
        # Return last N events
        return events[-limit:]
    
    def clear_history(self) -> None:
        """Clear event history"""
        self._event_history.clear()
    
    def get_subscriber_count(self, event_type: EventType) -> int:
        """Get number of subscribers for an event type"""
        return len(self._subscribers.get(event_type, []))
    
    def get_all_event_types(self) -> List[EventType]:
        """Get all event types that have subscribers"""
        return list(self._subscribers.keys())


# Helper functions for common events

async def emit_progress(
    manager: EventManager,
    message: str,
    progress: float = 0.0,
    session_id: Optional[str] = None
):
    """Emit a progress event"""
    await manager.emit(
        EventType.PROGRESS,
        {
            "message": message,
            "progress": progress
        },
        session_id=session_id
    )


async def emit_error(
    manager: EventManager,
    message: str,
    error_type: str = "general",
    details: Optional[Dict] = None,
    session_id: Optional[str] = None
):
    """Emit an error event"""
    await manager.emit(
        EventType.ERROR,
        {
            "message": message,
            "error_type": error_type,
            "details": details or {}
        },
        session_id=session_id
    )


async def emit_file_change(
    manager: EventManager,
    filename: str,
    change_type: str,
    directory: str,
    session_id: Optional[str] = None
):
    """Emit a file change event"""
    await manager.emit(
        EventType.FILE_CHANGE_DETECTED,
        {
            "filename": filename,
            "change_type": change_type,
            "directory": directory,
            "timestamp": datetime.utcnow().isoformat()
        },
        session_id=session_id
    )


async def emit_jolt_generated(
    manager: EventManager,
    jolt_spec: dict,
    input_file: str,
    target_file: str,
    session_id: Optional[str] = None
):
    """Emit a JOLT generated event"""
    await manager.emit(
        EventType.JOLT_GENERATED,
        {
            "jolt_spec": jolt_spec,
            "input_file": input_file,
            "target_file": target_file,
            "timestamp": datetime.utcnow().isoformat()
        },
        session_id=session_id
    )


async def emit_transformation_complete(
    manager: EventManager,
    output: dict,
    input_file: str,
    jolt_spec_file: str,
    session_id: Optional[str] = None
):
    """Emit a transformation complete event"""
    await manager.emit(
        EventType.TRANSFORMATION_COMPLETE,
        {
            "output": output,
            "input_file": input_file,
            "jolt_spec_file": jolt_spec_file,
            "timestamp": datetime.utcnow().isoformat()
        },
        session_id=session_id
    )


# Global event manager instance
event_manager = EventManager()