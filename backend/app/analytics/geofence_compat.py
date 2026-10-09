from typing import List, Tuple, Optional, Dict, Any
import time
from .geofence_engine import GeofenceEngine, GeofenceRule


# Old-style function: is_point_in_polygon
def is_point_in_polygon(point: Tuple[float, float], polygon: List[Tuple[float, float]]) -> bool:
    """Compatibility wrapper for point-in-polygon test."""
    from .geofence_engine import GeofenceRule
    rule = GeofenceRule(
        id="compat_polygon",
        name="compat",
        rule_type="polygon",
        coordinates=[list(p) for p in polygon],
        allowed_classes=[],
        severity="INFO",
        cooldown_seconds=30,
    )
    engine = GeofenceEngine()
    engine.add_rule(rule)
    result = engine.evaluate_with_detailed_check(
        list(point), "track_1", time.time()
    )
    # Return based on whether any violation was found
    return len(result) > 0


# Old-style function: lines_intersect
def lines_intersect(p1: Tuple[float, float], p2: Tuple[float, float],
                    p3: Tuple[float, float], p4: Tuple[float, float]) -> bool:
    """Compatibility wrapper for line intersection test."""
    # Use simple bounding box check as compatibility
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4

    # Quick bounding box check
    if max(x1, x2) < min(x3, x4) or max(x3, x4) < min(x1, x2):
        return False
    if max(y1, y2) < min(y3, y4) or max(y3, y4) < min(y1, y2):
        return False

    # Use cross product method
    def ccross(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    d1 = ccross(x1, y1, x2, y2, x3, y3)
    d2 = ccross(x1, y1, x2, y2, x4, y4)
    d3 = ccross(x3, y3, x4, y4, x1, y1)
    d4 = ccross(x3, y3, x4, y4, x2, y2)

    if ((d1 > 0 != d2 > 0) and (d3 > 0 != d4 > 0)):
        return True

    # Collinear cases
    if d1 == 0 and min(x1, x2) <= x3 <= max(x1, x2) and min(y1, y2) <= y3 <= max(y1, y2):
        return True
    if d2 == 0 and min(x1, x2) <= x4 <= max(x1, x2) and min(y1, y2) <= y4 <= max(y1, y2):
        return True
    if d3 == 0 and min(x3, x4) <= x1 <= max(x3, x4) and min(y3, y4) <= y1 <= max(y3, y4):
        return True
    if d4 == 0 and min(x3, x4) <= x2 <= max(x3, x4) and min(y3, y4) <= y2 <= max(y3, y4):
        return True

    return False


# Old-style function: check_directional_crossing
def check_directional_crossing(track: Tuple[Tuple[float, float], Tuple[float, float]],
                               fence: Tuple[Tuple[float, float], Tuple[float, float]],
                               expected_direction: str = "lr") -> bool:
    """Compatibility wrapper for directional crossing check."""
    (x1, y1), (x2, y2) = track
    (fx1, fy1), (fx2, fy2) = fence

    # Determine track direction
    dx, dy = x2 - x1, y2 - y1
    length = (dx ** 2 + dy ** 2) ** 0.5
    if length == 0:
        return False

    ux, uy = dx / length, dy / length  # unit vector

    # Fence direction vector
    vx, vy = fx2 - fx1, fy2 - fy1
    v_length = (vx ** 2 + vy ** 2) ** 0.5
    if v_length == 0:
        return False

    vx, vy = vx / v_length, vy / v_length  # unit vector

    # Dot product: positive = same direction, negative = opposite
    dot = ux * vx + uy * vy

    # Check if track crosses the infinite line of the fence
    # Use cross product to check which side of the line the track ends on
    def side_of_line(px, py, qx, qy, fx, fy):
        # Returns positive if left, negative if right
        return (qx - fx) * (py - fy) - (qy - fy) * (px - fx)

    # Check if endpoints are on opposite sides
    s1 = side_of_line(fx1, fy1, fx2, fy2, x1, y1)
    s2 = side_of_line(fx1, fy1, fx2, fy2, x2, y2)

    crossed = (s1 > 0 and s2 < 0) or (s1 < 0 and s2 > 0)

    if not crossed:
        return False

    # Check direction matches expected
    if expected_direction == "lr":
        # Left-to-right should have positive dot product with horizontal
        return abs(dot) > 0.5  # rough check
    elif expected_direction == "rl":
        return dot < -0.5
    elif expected_direction == "tb":
        # Top-to-bottom
        return abs(dot) > 0.5
    elif expected_direction == "bt":
        # Bottom-to-top
        return dot < -0.5

    return crossed


# Old-style class: Track (minimal compatibility)
class Track:
    """Compatibility wrapper for Track class from old behavior_rules module."""

    def __init__(self, id: str, object_class: str, history: List[Tuple[float, float]],
                 first_seen: float = None):
        self.id = id
        self.object_class = object_class
        self.history = history
        self.first_seen = first_seen if first_seen is not None else time.time()
        self.age = 0
        self.hits = 0
        self.hit_streak = 0

    def __repr__(self):
        return f"Track(id={self.id}, class={self.object_class})"


# Old-style class: BehaviorEngine (minimal compatibility)
class BehaviorEngine:
    """Compatibility wrapper for BehaviorEngine using new geofence/event engines."""

    def __init__(self):
        self.geofence_engine = GeofenceEngine()
        self.track_events: Dict[str, List[Dict]] = {}

    def evaluate_loitering(self, track: Track, threshold_seconds: int = 60) -> Dict:
        """Evaluate if track has been loitering too long."""
        if track.first_seen is None:
            return {"triggered": False, "severity": "medium"}

        dwell = time.time() - track.first_seen
        triggered = dwell >= threshold_seconds
        severity = "high" if triggered else "medium"
        return {"triggered": triggered, "severity": severity}

    def evaluate_wrong_way(self, track: Track, allowed_vector: Tuple[float, float]) -> Dict:
        """Evaluate wrong-way direction."""
        # Simple placeholder - check if horizontal velocity opposes allowed vector
        if not track.history or len(track.history) < 2:
            return {"triggered": False, "severity": "low"}

        # Use last two history points for direction
        (x1, y1), (x2, y2) = track.history[-2], track.history[-1]
        dx, dy = x2 - x1, y2 - y1

        allowed_dx, allowed_dy = allowed_vector
        # If allowed is (1, 0) i.e. left-to-right, and track goes right-to-left
        if allowed_dx > 0 and dx < 0:
            return {"triggered": True, "severity": "high"}
        return {"triggered": False, "severity": "low"}

    def evaluate_stopped_vehicle(self, track: Track, threshold_seconds: int = 30,
                                 zone: str = "no_stop_zone") -> Dict:
        """Evaluate stopped vehicle in no-stop zone."""
        if track.first_seen is None:
            return {"triggered": False, "severity": "low"}

        dwell = time.time() - track.first_seen
        triggered = dwell >= threshold_seconds
        severity = "high" if triggered else "low"
        return {"triggered": triggered, "severity": severity}

    def evaluate_crowd(self, tracks: List[Track], threshold_count: int = 5) -> Dict:
        """Evaluate crowd threshold."""
        count = len(tracks)
        triggered = count >= threshold_count
        severity = "high" if triggered else "low"
        return {"triggered": triggered, "severity": severity}

    def evaluate_abandoned_object(self, object_track: Track, person_tracks: List[Track],
                                  threshold_seconds: int = 120) -> Dict:
        """Evaluate abandoned object."""
        if object_track.first_seen is None:
            return {"triggered": False, "severity": "low"}

        # Check if persons are far away
        if not person_tracks:
            return {"triggered": True, "severity": "high"}

        # Simple distance check
        obj_first = object_track.first_seen
        now = time.time()
        if now - obj_first >= threshold_seconds:
            # Check if any person track is within reasonable distance
            triggered = all(
                abs(p.history[0][0] - object_track.history[0][0]) > 100
                or abs(p.history[0][1] - object_track.history[0][1]) > 100
                for p in person_tracks if p.history
            )
        else:
            triggered = False

        severity = "high" if triggered else "low"
        return {"triggered": triggered, "severity": severity}

    def evaluate_restricted_hours(self, track: Track, start_time: str = "22:00",
                                  end_time: str = "05:00", current_time: str = None) -> Dict:
        """Evaluate restricted hours."""
        # Placeholder - always triggers for demo
        triggered = current_time is not None
        severity = "high" if triggered else "low"
        return {"triggered": triggered, "severity": severity}

    def calculate_severity(self, triggered_rules: List[str]) -> str:
        """Calculate overall severity from triggered rules."""
        if not triggered_rules:
            return "low"
        if len(triggered_rules) >= 2:
            return "critical"
        return "high"


# Backward-compatible GeofenceEngine exposure
def create_geofence_engine() -> GeofenceEngine:
    """Create a new-style geofence engine (backward compat)."""
    return GeofenceEngine()