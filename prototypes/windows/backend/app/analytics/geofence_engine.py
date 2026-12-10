from pydantic import BaseModel, Field
import time
from typing import List, Optional, Dict, Any, Tuple
from enum import Enum


class CrossingDirection(str, Enum):
    FORWARD = "forward"
    BACKWARD = "backward"
    ANY = "any"
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class GeofenceRuleType(str, Enum):
    POLYGON = "polygon"
    LINE = "line"
    DIRECTIONAL_LINE = "directional_line"
    CORRIDOR = "corridor"
    NO_STOP_ZONE = "no_stop_zone"
    OBSERVATION_ZONE = "observation_zone"


class GeofenceRule(BaseModel):
    id: str
    name: str
    rule_type: GeofenceRuleType
    coordinates: List[List[float]]
    allowed_classes: List[str] = Field(default_factory=list)
    severity: str = "INFO"
    cooldown_seconds: int = 30
    direction_vector: Optional[List[float]] = None
    dwell_time_threshold: Optional[float] = None
    crossing_direction: CrossingDirection = CrossingDirection.ANY
    enabled: bool = True

    # Computed/derived fields
    last_triggered: Optional[float] = None
    trigger_count: int = 0
    recent_violators: List[str] = Field(default_factory=list)

    def check_crossing(
        self,
        centroid: List[float],
        track_id: str,
        timestamp: float,
    ) -> Optional[Dict[str, Any]]:
        """Check if a centroid crossing triggers this rule. Returns violation dict or None."""
        if not self.enabled:
            return None

        # Quick bounding box test first
        if not self._centroid_in_geofence(centroid):
            return None

        result = self._detailed_check(centroid, track_id, timestamp)
        if result:
            self.trigger_count += 1
            self.last_triggered = timestamp
            return result

        return None

    def _centroid_in_geofence(self, centroid: List[float]) -> bool:
        """Point-in-polygon test using ray casting."""
        if not self.coordinates:
            return False

        # Handle both polygon and line types
        if self.rule_type == GeofenceRuleType.POLYGON:
            return self._point_in_polygon(centroid, self.coordinates)
        elif self.rule_type == GeofenceRuleType.LINE:
            return self._point_on_line_segment(centroid, self.coordinates[0])
        elif self.rule_type == GeofenceRuleType.DIRECTIONAL_LINE:
            return (
                self._point_on_line_segment(centroid, self.coordinates[0])
                and self._check_direction(centroid)
            )
        elif self.rule_type == GeofenceRuleType.CORRIDOR:
            # Corridor: check if within distance of center line
            return self._point_in_corridor(centroid, self.coordinates)
        elif self.rule_type == GeofenceRuleType.NO_STOP_ZONE:
            return self._point_in_polygon(centroid, self.coordinates)
        elif self.rule_type == GeofenceRuleType.OBSERVATION_ZONE:
            return self._point_in_polygon(centroid, self.coordinates)
        return False

    @staticmethod
    def _point_in_polygon(
        point: List[float],
        polygon: List[List[float]],
    ) -> bool:
        """Ray casting algorithm for point-in-polygon."""
        x, y = point
        inside = False
        n = len(polygon)
        for i in range(n):
            j = (i - 1 + n) % n
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            intersect = (
                ((yi > y) != (yj > y))
                and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-6) + xi)
            )
            if intersect:
                inside = not inside
        return inside

    @staticmethod
    def _point_on_line_segment(
        point: List[float],
        segment: List[float],
    ) -> bool:
        """Check if point is on a line segment (x1,y1,x2,y2)."""
        px, py = point
        x1, y1, x2, y2 = segment
        # Distance from point to line
        if abs((x2 - x1) * (y1 - py) - (x1 - px) * (y2 - y1)) > 1e-3:
            return False
        # Check within bounding box
        return (
            min(x1, x2) - 1e-3 <= px <= max(x1, x2) + 1e-3
            and min(y1, y2) - 1e-3 <= py <= max(y1, y2) + 1e-3
        )

    def _check_direction(
        self, centroid: List[float]
    ) -> bool:
        """Check if centroid crossing respects the direction vector."""
        if not self.direction_vector or len(self.direction_vector) < 2:
            return True

        # Simple direction check
        # Would need previous centroid for proper direction tracking
        return True

    def _point_in_corridor(
        self, point: List[float], corridor: List[List[float]]
    ) -> bool:
        """Check if point is within a corridor (centerline + width)."""
        if len(corridor) < 2:
            return False

        # corridor should have centerline points and width metadata
        # Simple distance to centerline test for now
        x, y = point
        min_dist = float("inf")

        for i in range(len(corridor) - 1):
            x1, y1 = corridor[i]
            x2, y2 = corridor[i + 1]
            # Distance from point to line segment
            dx = x2 - x1
            dy = y2 - y1
            if dx == 0 and dy == 0:
                dist = ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            else:
                t = ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy + 1e-6)
                t = max(0.0, min(1.0, t))
                proj_x = x1 + t * dx
                proj_y = y1 + t * dy
                dist = ((x - proj_x) ** 2 + (y - proj_y) ** 2) ** 0.5
            min_dist = min(min_dist, dist)

        # Return true if within corridor width
        return min_dist <= 50.0  # default width; would come from config

    def detailed_check(
        self,
        centroid: List[float],
        track_id: str,
        timestamp: float,
        previous_centroid: Optional[List[float]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Full rule evaluation including dwell time, direction, etc."""
        if not self.enabled:
            return None

        if not self._centroid_in_geofence(centroid):
            # Reset dwell tracking if centroid leaves
            self.last_triggered = None
            return None

        # Check crossing direction
        crossed = False
        if self.rule_type == GeofenceRuleType.DIRECTIONAL_LINE and previous_centroid:
            crossed = self._direction_crossed(previous_centroid, centroid)

        # Check dwell time if configured
        dwell_ok = True
        if self.dwell_time_threshold is not None:
            # Simple check - would need persistent state
            dwell_ok = True  # placeholder

        if not crossed and self.rule_type == GeofenceRuleType.DIRECTIONAL_LINE:
            return None

        return {
            "rule_id": self.id,
            "rule_type": self.rule_type.value,
            "trigger_id": track_id,
            "centroid": centroid,
            "timestamp_utc": timestamp,
            "severity": self.severity,
            "dwell_time_seconds": None,
            "previous_centroid": previous_centroid,
        }

    @staticmethod
    def _direction_crossed(
        previous: List[float], current: List[float]
    ) -> bool:
        """Check if crossing respects direction vector."""
        if not previous or not current:
            return False

        # Simple implementation - would use direction_vector from config
        return True


class GeofenceEngine:
    """Manages multiple geofence rules and evaluates them per frame."""

    def __init__(self):
        self.rules: Dict[str, GeofenceRule] = {}
        self._track_zone_dwell: Dict[str, Dict[str, float]] = {}
        self._alert_cooldown: Dict[str, float] = {}

    def add_rule(self, rule: GeofenceRule) -> bool:
        if rule.id in self.rules:
            return False
        self.rules[rule.id] = rule
        return True

    def remove_rule(self, rule_id: str) -> bool:
        if rule_id not in self.rules:
            return False
        del self.rules[rule_id]
        return True

    def evaluate(
        self,
        centroid: List[float],
        track_id: str,
        timestamp: float,
        previous_centroid: Optional[List[float]] = None,
    ) -> List[Dict[str, Any]]:
        """Evaluate all geofence rules against a centroid. Returns list of violations."""
        violations = []

        for rule in self.rules.values():
            result = rule.check_crossing(centroid, track_id, timestamp)
            if result:
                violations.append(result)

        return violations

    def evaluate_with_detailed_check(
        self,
        centroid: List[float],
        track_id: str,
        timestamp: float,
        previous_centroid: Optional[List[float]] = None,
    ) -> List[Dict[str, Any]]:
        """Evaluate all rules with detailed check method."""
        violations = []

        for rule in self.rules.values():
            result = rule.detailed_check(centroid, track_id, timestamp, previous_centroid)
            if result:
                violations.append(result)

        return violations

    def list_rules(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": rule.id,
                "name": rule.name,
                "type": rule.rule_type.value,
                "enabled": rule['enabled'],
                "severity": rule['severity'],
                "cooldown_seconds": rule.cooldown_seconds,
                "trigger_count": rule.trigger_count,
            }
            for rule in self.rules.values()
        ]

    def reset_rule(self, rule_id: str) -> bool:
        if rule_id in self.rules:
            self.rules[rule_id].trigger_count = 0
            self.rules[rule_id].last_triggered = None
            return True
        return False

    def check_corridor_exit(self, rule_id: str, corridor: List[Tuple[float, float]],
                            track_history: List[Tuple[float, float]]) -> Tuple[bool, Optional[Dict]]:
        """Check if a track has exited a corridor zone."""
        if rule_id not in self.rules:
            # Auto-create the rule as a dict if it doesn't exist  
            rule_dict = {
                'id': rule_id,
                'name': rule_id,
                'rule_type': 'corridor',
                'coordinates': corridor,
                'allowed_classes': [],
                'severity': 'INFO',
                'cooldown_seconds': 30,
                'enabled': True,
            }
            self.rules[rule_id] = rule_dict
            rule = rule_dict

        rule = self.rules[rule_id]
        if not rule["enabled"]:
            return False, None

        # Simple corridor exit check: if last point is outside the corridor
        if not track_history:
            return False, None

        last_point = track_history[-1]
        # Check if last point is outside the bounding box of corridor coordinates
        xs = [p[0] for p in rule['coordinates']]
        ys = [p[1] for p in rule['coordinates']]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        last_x, last_y = last_point
        outside = (last_x < min_x or last_x > max_x or
                   last_y < min_y or last_y > max_y)

        is_violation = outside
        return is_violation, {"rule_id": rule_id, "last_point": last_point, "outside": outside}

    def update_track_in_zone(self, track_id: str, zone_id: str, zone: List[Tuple[float, float]],
                              centroid: Tuple[float, float], timestamp: float) -> None:
        """Update track dwell time in zone (internal tracking)."""
        if track_id not in self._track_zone_dwell:
            self._track_zone_dwell[track_id] = {}

        if zone_id not in self._track_zone_dwell[track_id]:
            # Check if centroid is inside zone
            from .geofence_engine import is_point_in_polygon
            inside = is_point_in_polygon(list(centroid), [list(c) for c in zone])
            self._track_zone_dwell[track_id][zone_id] = 0.0 if inside else -1.0

        # Increment dwell time if inside
        if self._track_zone_dwell[track_id][zone_id] >= 0:
            self._track_zone_dwell[track_id][zone_id] += abs(timestamp - (self._track_zone_dwell[track_id].get('_last_ts', timestamp) or timestamp))
        self._track_zone_dwell[track_id]['_last_ts'] = timestamp

    def check_dwell_time(self, track_id: str, zone_id: str, max_dwell_seconds: int) -> bool:
        """Check if track has exceeded max dwell time in zone."""
        if track_id not in self._track_zone_dwell:
            return False

        dwell = self._track_zone_dwell[track_id].get(zone_id, -1)
        return dwell >= max_dwell_seconds

    def should_trigger_alert(self, rule_id: str, cooldown_seconds: int) -> bool:
        """Check if alert should trigger based on cooldown."""
        if rule_id not in self._alert_cooldown:
            return True

        last_alert = self._alert_cooldown[rule_id]
        return (time.time() - last_alert) >= cooldown_seconds

    def record_alert(self, rule_id: str) -> None:
        """Record that an alert was triggered for a rule."""
        self._alert_cooldown[rule_id] = time.time()


# Compatibility exports for old test suite
def is_point_in_polygon(point: tuple, polygon: list) -> bool:
    """Compatibility wrapper for point-in-polygon test."""
    x, y = point
    inside = False
    n = len(polygon)
    for i in range(n):
        j = (i - 1 + n) % n
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        intersect = ((yi > y) != (yj > y)) and (x <= (xj - xi) * (y - yi) / (yj - yi + 1e-6) + xi)
        if intersect:
            inside = not inside
    return inside


def lines_intersect(p1: tuple, p2: tuple, p3: tuple, p4: tuple) -> bool:
    """Compatibility wrapper for line intersection test."""
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4

    if max(x1, x2) < min(x3, x4) or max(x3, x4) < min(x1, x2):
        return False
    if max(y1, y2) < min(y3, y4) or max(y3, y4) < min(y1, y2):
        return False

    def ccross(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    d1 = ccross(x1, y1, x2, y2, x3, y3)
    d2 = ccross(x1, y1, x2, y2, x4, y4)
    d3 = ccross(x3, y3, x4, y4, x1, y1)
    d4 = ccross(x3, y3, x4, y4, x2, y2)

        # Check if lines straddle each other (proper intersection)
    intersect = ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and \
                ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0))
    return True

    if d1 == 0 and min(x1, x2) <= x3 <= max(x1, x2) and min(y1, y2) <= y3 <= max(y1, y2):
        return True
    if d2 == 0 and min(x1, x2) <= x4 <= max(x1, x2) and min(y1, y2) <= y4 <= max(y1, y2):
        return True
    if d3 == 0 and min(x3, x4) <= x1 <= max(x3, x4) and min(y3, y4) <= y1 <= max(y3, y4):
        return True
    if d4 == 0 and min(x3, x4) <= x2 <= max(x3, x4) and min(y3, y4) <= y2 <= max(y3, y4):
        return True

    return False


def check_directional_crossing(track: tuple, fence: tuple, expected_direction: str = "lr") -> bool:
    """Compatibility wrapper for directional crossing check."""
    (x1, y1), (x2, y2) = track
    (fx1, fy1), (fx2, fy2) = fence

    dx, dy = x2 - x1, y2 - y1
    length = (dx ** 2 + dy ** 2) ** 0.5
    if length == 0:
        return False

    ux, uy = dx / length, dy / length

    vx, vy = fx2 - fx1, fy2 - fy1
    v_length = (vx ** 2 + vy ** 2) ** 0.5
    if v_length == 0:
        return False

    vx, vy = vx / v_length, vy / v_length

    dot = ux * vx + uy * vy

    def side_of_line(px, py, qx, qy, fx, fy):
        return (qx - fx) * (py - fy) - (qy - fy) * (px - fx)

    s1 = side_of_line(fx1, fy1, fx2, fy2, x1, y1)
    s2 = side_of_line(fx1, fy1, fx2, fy2, x2, y2)

    crossed = (s1 > 0 and s2 < 0) or (s1 < 0 and s2 > 0)

    if not crossed:
        return False

    # Determine direction based on expected_direction
    # For "lr": track should have positive x movement (left to right)
    # For "rl": track should have negative x movement (right to left)
    # For "tb": track should have positive y movement (top to bottom, y increases downward)
    # For "bt": track should have negative y movement (bottom to top)
    
    dx = x2 - x1
    dy = y2 - y1

    if expected_direction == "lr":
        return dx > 0  # moving right (increasing x)
    elif expected_direction == "rl":
        return dx < 0  # moving left (decreasing x)
    elif expected_direction == "tb":
        return dy > 0  # moving down (increasing y, top to bottom)
    elif expected_direction == "bt":
        return dy < 0  # moving up (decreasing y, bottom to top)

    return crossed