import pytest
import time
from app.analytics.behavior_rules import BehaviorEngine, Track

def test_loitering_rule_triggers():
    engine = BehaviorEngine()
    track = Track(id="1", object_class="person", history=[(10, 10), (12, 12)], first_seen=time.time() - 70)
    result = engine.evaluate_loitering(track, threshold_seconds=60)
    assert result.triggered is True
    assert result.severity == "medium"

def test_loitering_rule_passes():
    engine = BehaviorEngine()
    track = Track(id="2", object_class="person", history=[(10, 10), (50, 50)], first_seen=time.time() - 10)
    result = engine.evaluate_loitering(track, threshold_seconds=60)
    assert result.triggered is False

def test_wrong_way_rule():
    engine = BehaviorEngine()
    track = Track(id="3", object_class="vehicle", history=[(100, 50), (10, 50)]) # moving right to left
    allowed_vector = (1, 0) # left to right
    result = engine.evaluate_wrong_way(track, allowed_vector)
    assert result.triggered is True
    assert result.severity == "high"

def test_stopped_vehicle_rule():
    engine = BehaviorEngine()
    track = Track(id="4", object_class="vehicle", history=[(50, 50)] * 10, first_seen=time.time() - 40)
    result = engine.evaluate_stopped_vehicle(track, threshold_seconds=30, zone="no_stop_zone")
    assert result.triggered is True

def test_crowd_threshold():
    engine = BehaviorEngine()
    tracks = [
        Track(id=str(i), object_class="person", history=[(i*10, i*10)])
        for i in range(6)
    ]
    result = engine.evaluate_crowd(tracks, threshold_count=5)
    assert result.triggered is True

def test_abandoned_object():
    engine = BehaviorEngine()
    object_track = Track(id="obj1", object_class="backpack", history=[(100, 100)], first_seen=time.time() - 150)
    person_tracks = [Track(id="p1", object_class="person", history=[(500, 500)])] # Far away
    
    result = engine.evaluate_abandoned_object(object_track, person_tracks, threshold_seconds=120)
    assert result.triggered is True
    assert result.severity == "high"

def test_restricted_hours():
    engine = BehaviorEngine()
    track = Track(id="5", object_class="person", history=[(10, 10)])
    # Mocking current time to be within restricted hours (e.g., 23:00)
    current_time_str = "23:00"
    result = engine.evaluate_restricted_hours(track, start_time="22:00", end_time="05:00", current_time=current_time_str)
    assert result.triggered is True

def test_severity_scoring():
    engine = BehaviorEngine()
    score = engine.calculate_severity(["restricted_hours", "loitering"])
    assert score == "critical" # Two rules triggered elevate severity
