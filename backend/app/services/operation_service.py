"""
In-memory, thread-safe Operation Registry for server-side task cancellation.
Manages operations across Single Paper Analysis, Batch Analysis, and Research Gap Detection.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import logging
import threading
from typing import Any, Callable, Dict, Optional, TypeVar
import uuid

import httpx
from starlette.requests import Request

logger = logging.getLogger(__name__)


class OperationState(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class OperationCancelledException(Exception):
    """Raised when an operation is cancelled by the user."""
    pass


@dataclass
class Operation:
    operation_id: str
    type: str
    status: OperationState = OperationState.PENDING
    cancellation_event: threading.Event = field(default_factory=threading.Event)
    active_response: Optional[httpx.Response] = None
    progress: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    duration_ms: Optional[int] = None
    stage_timings: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class OperationRegistry:
    """
    Singleton in-memory thread-safe registry tracking active operations and HTTP streaming responses.
    """

    _instance: Optional["OperationRegistry"] = None
    _class_lock = threading.Lock()
    _operations: Dict[str, Operation]
    _lock: threading.Lock

    def __new__(cls) -> "OperationRegistry":
        with cls._class_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._operations = {}
                cls._instance._lock = threading.Lock()
            return cls._instance

    def create_operation(
        self, operation_type: str, metadata: Optional[Dict[str, Any]] = None
    ) -> Operation:
        """
        Create and register a new operation with a backend-generated UUID.
        """
        op_id = str(uuid.uuid4())
        op = Operation(
            operation_id=op_id,
            type=operation_type,
            status=OperationState.PENDING,
            metadata=metadata or {},
        )
        with self._lock:
            self._operations[op_id] = op
        logger.info("Registered operation %s (type=%s)", op_id, operation_type)
        return op

    def get_operation(self, operation_id: str) -> Optional[Operation]:
        """
        Retrieve an operation by ID.
        """
        with self._lock:
            return self._operations.get(operation_id)

    def cancel_operation(self, operation_id: str) -> bool:
        """
        Idempotent cancellation of an operation.
        Triggers thread event and forcibly closes active httpx response connection to abort Ollama generation.
        """
        response_to_close: Optional[httpx.Response] = None
        with self._lock:
            op = self._operations.get(operation_id)
            if not op:
                logger.warning("Attempted to cancel unknown operation %s", operation_id)
                return False

            if op.status in (OperationState.COMPLETED, OperationState.FAILED, OperationState.CANCELLED):
                logger.info(
                    "Operation %s already in terminal state %s. Cancellation call is harmless.",
                    operation_id,
                    op.status.value,
                )
                op.cancellation_event.set()
                return True

            op.status = OperationState.CANCELLED
            op.updated_at = datetime.now(timezone.utc)
            op.cancellation_event.set()
            response_to_close = op.active_response

        # Safely close response connection outside the lock to break blocking socket read
        if response_to_close is not None:
            try:
                logger.info("Forcibly closing HTTP stream response for operation %s", operation_id)
                response_to_close.close()
            except Exception as exc:
                logger.warning("Error while closing response for operation %s: %s", operation_id, exc)

        logger.info("Successfully cancelled operation %s", operation_id)
        return True

    def attach_response(self, operation_id: str, response: httpx.Response) -> None:
        """
        Attach an active httpx.Response object to an operation.
        """
        with self._lock:
            op = self._operations.get(operation_id)
            if op:
                op.active_response = response
                # If cancellation was requested before stream attachment, close immediately
                if op.cancellation_event.is_set():
                    try:
                        response.close()
                    except Exception:
                        pass

    def detach_response(self, operation_id: str) -> None:
        """
        Detach an active httpx.Response object from an operation.
        """
        with self._lock:
            op = self._operations.get(operation_id)
            if op:
                op.active_response = None

    def is_cancelled(self, operation_id: Optional[str]) -> bool:
        """
        Check if an operation has been cancelled.
        """
        if not operation_id:
            return False
        with self._lock:
            op = self._operations.get(operation_id)
            if not op:
                return False
            return op.cancellation_event.is_set() or op.status == OperationState.CANCELLED

    def set_status(
        self,
        operation_id: str,
        status: OperationState,
        error_message: Optional[str] = None,
    ) -> None:
        """
        Update the status of an operation.
        """
        with self._lock:
            op = self._operations.get(operation_id)
            if op:
                # Do not overwrite CANCELLED state
                if op.status == OperationState.CANCELLED and status != OperationState.CANCELLED:
                    return
                op.status = status
                op.updated_at = datetime.now(timezone.utc)
                if error_message:
                    op.error_message = error_message

    def record_timing(self, operation_id: str, stage: str, duration_ms: int) -> None:
        """
        Record the timing for a specific stage.
        """
        with self._lock:
            op = self._operations.get(operation_id)
            if op:
                op.stage_timings[stage] = duration_ms
                op.updated_at = datetime.now(timezone.utc)

    def set_total_duration(self, operation_id: str, duration_ms: int) -> None:
        """
        Record total duration of the operation.
        """
        with self._lock:
            op = self._operations.get(operation_id)
            if op:
                op.duration_ms = duration_ms
                op.updated_at = datetime.now(timezone.utc)

    def update_progress(
        self,
        operation_id: str,
        progress: Dict[str, Any],
    ) -> None:
        """
        Update the progress dictionary of an operation (merges with existing).
        """
        with self._lock:
            op = self._operations.get(operation_id)
            if op:
                if op.progress is None:
                    op.progress = {}
                op.progress.update(progress)
                op.updated_at = datetime.now(timezone.utc)

    def add_metadata_list_item(self, operation_id: str, key: str, item: Any) -> None:
        """
        Safely append an item to a list within the operation metadata.
        """
        with self._lock:
            op = self._operations.get(operation_id)
            if op:
                if key not in op.metadata:
                    op.metadata[key] = []
                op.metadata[key].append(item)
                op.updated_at = datetime.now(timezone.utc)

def get_operation_registry() -> OperationRegistry:
    """Dependency helper to get singleton OperationRegistry."""
    return OperationRegistry()


T = TypeVar("T")


async def run_with_disconnect_monitor(
    worker_fn: Callable[[], T],
    request: Request,
    operation_id: Optional[str],
) -> T:
    """
    Run synchronous worker_fn in a worker threadpool while asynchronously monitoring
    the ASGI request for client disconnects (e.g. Axios timeout or browser abort).
    If disconnect is detected, the operation is cancelled in the registry immediately.
    """
    if not operation_id:
        return await asyncio.to_thread(worker_fn)

    stop_event = asyncio.Event()

    async def _monitor():
        while not stop_event.is_set():
            if await request.is_disconnected():
                logger.info("Client disconnect detected for operation %s. Triggering cancellation.", operation_id)
                registry = get_operation_registry()
                registry.cancel_operation(operation_id)
                break
            try:
                await asyncio.sleep(0.5)
            except asyncio.CancelledError:
                break

    monitor_task = asyncio.create_task(_monitor())
    try:
        return await asyncio.to_thread(worker_fn)
    finally:
        stop_event.set()
        await monitor_task
