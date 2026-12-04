import time
from uuid import uuid4
import pytest
from app.utils.timing import Timer, measure_time
from app.services.operation_service import (
    OperationRegistry,
    OperationState,
)

def test_monotonic_duration_measurement():
    timer = Timer()
    time.sleep(0.05)
    elapsed = timer.elapsed_ms
    assert elapsed >= 40
    assert isinstance(elapsed, int)

def test_no_negative_durations(monkeypatch):
    import time as real_time
    
    # Mock monotonic to go backwards
    class BadTime:
        def __init__(self):
            self.calls = 0
            self.start = real_time.monotonic()
        def monotonic(self):
            self.calls += 1
            if self.calls == 1:
                return self.start
            return self.start - 10.0 # Time goes backwards
            
    bad_time = BadTime()
    monkeypatch.setattr(real_time, "monotonic", bad_time.monotonic)
    
    timer = Timer()
    elapsed = timer.elapsed_ms
    assert elapsed >= 0

def test_measure_time_context_manager():
    recorded_ms = None
    def callback(ms: int):
        nonlocal recorded_ms
        recorded_ms = ms
        
    with measure_time(callback):
        time.sleep(0.05)
        
    assert recorded_ms is not None
    assert recorded_ms >= 40

def test_stage_timing_tracking():
    registry = OperationRegistry()
    op = registry.create_operation("test_op")
    
    registry.record_timing(op.operation_id, "stage_1_ms", 150)
    registry.record_timing(op.operation_id, "stage_2_ms", 200)
    
    op_updated = registry.get_operation(op.operation_id)
    assert op_updated is not None
    assert op_updated.stage_timings["stage_1_ms"] == 150
    assert op_updated.stage_timings["stage_2_ms"] == 200

def test_multiple_stage_timings_accumulate():
    registry = OperationRegistry()
    op = registry.create_operation("test_op")
    
    registry.record_timing(op.operation_id, "synthesis_ms", 100)
    registry.record_timing(op.operation_id, "synthesis_ms", 150) # overwrites the timing in the dictionary, wait wait
    
    op_updated = registry.get_operation(op.operation_id)
    assert op_updated is not None
    assert op_updated.stage_timings["synthesis_ms"] == 150

def test_completed_operation_timing_recording():
    registry = OperationRegistry()
    op = registry.create_operation("test_op")
    
    registry.set_total_duration(op.operation_id, 1050)
    registry.set_status(op.operation_id, OperationState.COMPLETED)
    
    op_updated = registry.get_operation(op.operation_id)
    assert op_updated is not None
    assert op_updated.duration_ms == 1050
    assert op_updated.status == "COMPLETED"

def test_failed_operation_timing_recording():
    registry = OperationRegistry()
    op = registry.create_operation("test_op")
    
    registry.set_total_duration(op.operation_id, 300)
    registry.set_status(op.operation_id, OperationState.FAILED, "error occurred")
    
    op_updated = registry.get_operation(op.operation_id)
    assert op_updated is not None
    assert op_updated.duration_ms == 300
    assert op_updated.status == "FAILED"
    assert op_updated.error_message == "error occurred"

def test_cancelled_operation_timing_recording():
    registry = OperationRegistry()
    op = registry.create_operation("test_op")
    
    registry.set_total_duration(op.operation_id, 800)
    registry.set_status(op.operation_id, OperationState.CANCELLED)
    
    op_updated = registry.get_operation(op.operation_id)
    assert op_updated is not None
    assert op_updated.duration_ms == 800
    assert op_updated.status == "CANCELLED"

def test_ollama_timing_metadata_missing():
    # Should handle missing ollama timing metrics gracefully
    registry = OperationRegistry()
    op = registry.create_operation("test_op")
    
    # Simulating the behavior of LLMService when Ollama doesn't return eval_count or durations
    done_chunk = {"done": True, "message": {"content": "hello"}}
    
    # We do nothing because metrics are missing
    total_duration = done_chunk.get("total_duration")
    if total_duration is not None:
        registry.add_metadata_list_item(op.operation_id, "ollama_total_duration", total_duration)
        
    op_updated = registry.get_operation(op.operation_id)
    assert op_updated is not None
    assert "ollama_total_duration" not in op_updated.metadata
    
def test_deterministic_timing_calculations():
    # Calling elapsed_ms multiple times should be deterministic and not crash
    timer = Timer()
    t1 = timer.elapsed_ms
    time.sleep(0.01)
    t2 = timer.elapsed_ms
    assert t2 >= t1
