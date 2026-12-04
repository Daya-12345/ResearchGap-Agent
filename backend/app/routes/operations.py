"""
REST API routes for Operation registration, monitoring, and cancellation.

Endpoints:
    POST /operations/start           – Backend creates & registers an operation, returning operation_id
    POST /operations/{id}/cancel      – Trigger cancellation for a pending or running operation
    GET  /operations/{id}             – Retrieve operation state and status
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.operation import CreateOperationRequest, OperationRead
from app.services.operation_service import OperationRegistry, get_operation_registry

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Operations"])


@router.post(
    "/operations/start",
    response_model=OperationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new operation and issue a backend operation_id",
)
def start_operation(
    request: CreateOperationRequest,
    registry: OperationRegistry = Depends(get_operation_registry),
):
    """
    Create a new operation in PENDING state and return its backend-generated operation_id.
    """
    op = registry.create_operation(
        operation_type=request.type,
        metadata=request.metadata,
    )
    return op


@router.post(
    "/operations/{operation_id}/cancel",
    response_model=OperationRead,
    status_code=status.HTTP_200_OK,
    summary="Cancel a pending or active operation",
)
def cancel_operation(
    operation_id: str,
    registry: OperationRegistry = Depends(get_operation_registry),
):
    """
    Cancel an active or pending operation by ID.
    Immediately sets cancellation event and closes active HTTP stream to terminate LLM generation.
    Idempotent: safe to call on completed/cancelled operations.
    """
    success = registry.cancel_operation(operation_id)
    op = registry.get_operation(operation_id)
    if not op:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Operation {operation_id} not found.",
        )
    return op


@router.get(
    "/operations/{operation_id}",
    response_model=OperationRead,
    status_code=status.HTTP_200_OK,
    summary="Get operation status",
)
def get_operation_status(
    operation_id: str,
    registry: OperationRegistry = Depends(get_operation_registry),
):
    """
    Retrieve current status and details for an operation.
    """
    op = registry.get_operation(operation_id)
    if not op:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Operation {operation_id} not found.",
        )
    return op
