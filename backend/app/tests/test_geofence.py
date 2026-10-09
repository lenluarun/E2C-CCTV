import pytest
import time
from app.analytics.geofence_engine import (
    is_point_in_polygon,
    lines_intersect,
    check_directional_crossing,
    GeofenceEngine
)

def test_point_in_polygon_inside():
    polygon = [(0, 0), (10, 0), (10, 10), (0, 10)]
    point = (5, 5)
    assert is_point_in_polygon(point, polygon) is True

def test_point_in_polygon_outside():
    polygon = [(0, 0), (10, 0), (10, 10), (0, 10)]
    point = (15, 5)
    assert is_point_in_polygon(point, polygon) is False

def test_point_in_polygon_on_edge():
    polygon = [(0, 0), (10, 0), (10, 10), (0, 10)]
    point = (10, 5)
    assert is_point_in_polygon(point, polygon) is True

def test_point_in_polygon_triangle():
    polygon = [(0, 0), (10, 0), (5, 10)]
    point = (5, 5)
    assert is_point_in_polygon(point, polygon) is True

def test_point_in_polygon_empty():
    polygon = []
    point = (5, 5)
    assert is_point_in_polygon(point, polygon) is False

def test_line_crossing_intersects():
    line1 = ((0, 0), (10, 10))
    line2 = ((0, 10), (10, 0))
    assert lines_intersect(line1[0], line1[1], line2[0], line2[1]) is True

def test_line_crossing_parallel():
    line1 = ((0, 0), (10, 0))
    line2 = ((0, 10), (10, 10))
    assert lines_intersect(line1[0], line1[1], line2[0], line2[1]) is False

def test_line_crossing_no_intersect():
    line1 = ((0, 0), (5, 5))
    line2 = ((6, 6), (10, 10))
    assert lines_intersect(line1[0], line1[1], line2[0], line2[1]) is False

def test_directional_crossing():
    # Crossing from left to right vs right to left
    fence = ((5, 0), (5, 10))
    track_lr = ((0, 5), (10, 5))
    track_rl = ((10, 5), (0, 5))
    
    assert check_directional_crossing(track_lr, fence, expected_direction="lr") is True
    assert check_directional_crossing(track_rl, fence, expected_direction="lr") is False

def test_corridor_exit():
    engine = GeofenceEngine()
    corridor = [(0, 0), (10, 0), (10, 30), (0, 30)]
    track_history = [(5, 5), (5, 15), (5, 25), (15, 25)] # Exits corridor at the end
    is_violation, _ = engine.check_corridor_exit("corridor_1", corridor, track_history)
    assert is_violation is True

def test_dwell_violation():
    engine = GeofenceEngine()
    zone = [(0, 0), (10, 0), (10, 10), (0, 10)]
    # Simulate track staying in zone for 60 seconds
    track_id = "track_123"
    engine.update_track_in_zone(track_id, "zone_1", zone, (5, 5), timestamp=time.time() - 65)
    engine.update_track_in_zone(track_id, "zone_1", zone, (6, 6), timestamp=time.time())
    
    is_violation = engine.check_dwell_time(track_id, "zone_1", max_dwell_seconds=60)
    assert is_violation is True

def test_alert_cooldown():
    engine = GeofenceEngine()
    rule_id = "rule_1"
    assert engine.should_trigger_alert(rule_id, cooldown_seconds=60) is True
    engine.record_alert(rule_id)
    assert engine.should_trigger_alert(rule_id, cooldown_seconds=60) is False
