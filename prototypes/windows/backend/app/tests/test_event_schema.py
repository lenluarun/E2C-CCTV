import pytest
from pydantic import ValidationError
from app.schemas.events import Event, EventCreate, EventUpdate, EventSeverity, EventType

def test_event_create_valid():
    event_data = {
        "event_type": "intrusion",
        "severity": "high",
        "camera_id": "cam_01",
        "description": "Person entered restricted zone",
        "metadata": {"track_id": "123"}
    }
    event = EventCreate(**event_data)
    assert event.event_type == EventType.INTRUSION
    assert event.severity == EventSeverity.HIGH
    assert event.camera_id == "cam_01"

def test_event_severity_enum():
    assert EventSeverity.LOW == "low"
    assert EventSeverity.MEDIUM == "medium"
    assert EventSeverity.HIGH == "high"
    assert EventSeverity.CRITICAL == "critical"

def test_event_type_enum():
    assert EventType.INTRUSION == "intrusion"
    assert EventType.LOITERING == "loitering"
    assert EventType.WRONG_WAY == "wrong_way"
    assert EventType.ABANDONED_OBJECT == "abandoned_object"

def test_event_required_fields():
    with pytest.raises(ValidationError):
        EventCreate(event_type="intrusion", camera_id="cam_01") # Missing severity and description

def test_event_update_acknowledge():
    update = EventUpdate(status="acknowledged")
    assert update.status == "acknowledged"

def test_event_update_escalate():
    update = EventUpdate(severity="critical", notes="Escalating due to confirmation")
    assert update.severity == EventSeverity.CRITICAL
    assert update.notes == "Escalating due to confirmation"

def test_event_update_close():
    update = EventUpdate(status="closed")
    assert update.status == "closed"
