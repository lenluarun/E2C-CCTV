import asyncio
from typing import Callable, Dict, List, Any

class EventBus:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.subscribers = {}
            cls._instance.queue = asyncio.Queue()
            cls._instance._running = False
        return cls._instance

    def __init__(self):
        # State initialized in __new__ to enforce singleton properties properly
        pass

    def subscribe(self, event_type: str, callback: Callable[[Any], None]):
        """Subscribe to a specific event type."""
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(callback)

    async def publish(self, event_type: str, data: Any):
        """Publish an event to the bus."""
        await self.queue.put((event_type, data))

    async def start(self):
        """Start the event bus background task."""
        if self._running:
            return
        self._running = True
        while self._running:
            event_type, data = await self.queue.get()
            callbacks = self.subscribers.get(event_type, [])
            for callback in callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(data)
                    else:
                        callback(data)
                except Exception as e:
                    print(f"Error executing callback for event {event_type}: {e}")
            self.queue.task_done()

    def stop(self):
        """Stop the event bus."""
        self._running = False

event_bus = EventBus()
