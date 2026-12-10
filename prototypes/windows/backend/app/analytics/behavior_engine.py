import time
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from .geofence_engine import point_in_polygon

@dataclass
class BehaviorEvent:
    rule_id: str
    description: str
    track_ids: List[str]
    threshold_crossed: Any
    evidence: Dict[str, Any]

class BehaviorRule(ABC):
    def __init__(self, rule_id: str):
        self.rule_id = rule_id

    @abstractmethod
    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        pass

class LoiteringRule(BehaviorRule):
    def __init__(self, rule_id: str, zone: List[Tuple[float, float]], threshold_seconds: float):
        super().__init__(rule_id)
        self.zone = zone
        self.threshold_seconds = threshold_seconds

    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        events = []
        for track in tracks:
            history = track.get("history", [])
            if not history:
                continue
            centroid = history[-1]
            if track.get("dwell_time_seconds", 0) > self.threshold_seconds and point_in_polygon(centroid, self.zone):
                events.append(BehaviorEvent(
                    rule_id=self.rule_id,
                    description=f"Loitering detected: {track['label']} > {self.threshold_seconds}s",
                    track_ids=[track["id"]],
                    threshold_crossed=self.threshold_seconds,
                    evidence={"dwell_time": track.get("dwell_time_seconds"), "centroid": centroid}
                ))
        return events

class RepeatedApproachRule(BehaviorRule):
    def __init__(self, rule_id: str, perimeter: List[Tuple[float, float]], threshold_count: int = 3):
        super().__init__(rule_id)
        self.perimeter = perimeter
        self.threshold_count = threshold_count
        self.approach_counts: Dict[str, int] = {}
        self.last_state: Dict[str, bool] = {} # True if near perimeter

    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        events = []
        for track in tracks:
            tid = track["id"]
            history = track.get("history", [])
            if not history:
                continue
            
            # Simple check if distance to any point in perimeter is small (mock logic for approach)
            centroid = history[-1]
            min_dist = min(( (centroid[0]-px)**2 + (centroid[1]-py)**2 )**0.5 for px, py in self.perimeter)
            is_near = min_dist < 50.0  # arbitrary distance
            
            was_near = self.last_state.get(tid, False)
            if is_near and not was_near:
                self.approach_counts[tid] = self.approach_counts.get(tid, 0) + 1
                
            self.last_state[tid] = is_near
            
            if self.approach_counts.get(tid, 0) >= self.threshold_count:
                events.append(BehaviorEvent(
                    rule_id=self.rule_id,
                    description=f"Repeated approaches detected for {track['label']}",
                    track_ids=[tid],
                    threshold_crossed=self.threshold_count,
                    evidence={"approaches": self.approach_counts[tid]}
                ))
                # Reset after alerting
                self.approach_counts[tid] = 0
                
        return events

class WrongWayRule(BehaviorRule):
    def __init__(self, rule_id: str, allowed_direction: str):
        super().__init__(rule_id)
        self.allowed_direction = allowed_direction

    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        events = []
        for track in tracks:
            movement_dir = track.get("movement_direction", "UNKNOWN")
            if movement_dir != "STATIONARY" and movement_dir != "UNKNOWN" and movement_dir != self.allowed_direction:
                # Basic check, real logic would use corridor orientation
                # This just ensures we implemented the rule template
                events.append(BehaviorEvent(
                    rule_id=self.rule_id,
                    description=f"Wrong way movement by {track['label']}",
                    track_ids=[track["id"]],
                    threshold_crossed=self.allowed_direction,
                    evidence={"direction": movement_dir}
                ))
        return events

class StoppedVehicleRule(BehaviorRule):
    def __init__(self, rule_id: str, zone: List[Tuple[float, float]], threshold_seconds: float):
        super().__init__(rule_id)
        self.zone = zone
        self.threshold_seconds = threshold_seconds

    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        events = []
        for track in tracks:
            if track["label"] not in ["car", "truck", "bus", "motorcycle"]:
                continue
            history = track.get("history", [])
            if not history:
                continue
            centroid = history[-1]
            if track.get("dwell_time_seconds", 0) > self.threshold_seconds and point_in_polygon(centroid, self.zone):
                events.append(BehaviorEvent(
                    rule_id=self.rule_id,
                    description=f"Stopped vehicle detected: {track['label']}",
                    track_ids=[track["id"]],
                    threshold_crossed=self.threshold_seconds,
                    evidence={"dwell_time": track.get("dwell_time_seconds")}
                ))
        return events

class CrowdThresholdRule(BehaviorRule):
    def __init__(self, rule_id: str, zone: List[Tuple[float, float]], max_people: int):
        super().__init__(rule_id)
        self.zone = zone
        self.max_people = max_people

    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        people_in_zone = []
        for track in tracks:
            if track["label"] == "person":
                history = track.get("history", [])
                if history and point_in_polygon(history[-1], self.zone):
                    people_in_zone.append(track["id"])
                    
        if len(people_in_zone) > self.max_people:
            return [BehaviorEvent(
                rule_id=self.rule_id,
                description=f"Crowd threshold exceeded: {len(people_in_zone)} people",
                track_ids=people_in_zone,
                threshold_crossed=self.max_people,
                evidence={"count": len(people_in_zone)}
            )]
        return []

class AbandonedObjectRule(BehaviorRule):
    def __init__(self, rule_id: str, threshold_seconds: float):
        super().__init__(rule_id)
        self.threshold_seconds = threshold_seconds

    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        events = []
        objects = [t for t in tracks if t["label"] in ["backpack", "handbag", "suitcase"]]
        people = [t for t in tracks if t["label"] == "person"]
        
        for obj in objects:
            if obj.get("dwell_time_seconds", 0) > self.threshold_seconds:
                # Check nearest person
                obj_pos = obj["history"][-1] if obj.get("history") else None
                if not obj_pos:
                    continue
                    
                min_dist = float('inf')
                for p in people:
                    p_pos = p["history"][-1] if p.get("history") else None
                    if p_pos:
                        dist = ((p_pos[0]-obj_pos[0])**2 + (p_pos[1]-obj_pos[1])**2)**0.5
                        if dist < min_dist:
                            min_dist = dist
                            
                if min_dist > 150.0: # object is isolated
                    events.append(BehaviorEvent(
                        rule_id=self.rule_id,
                        description=f"Abandoned object detected: {obj['label']}",
                        track_ids=[obj["id"]],
                        threshold_crossed=self.threshold_seconds,
                        evidence={"dwell_time": obj.get("dwell_time_seconds"), "nearest_person_dist": min_dist}
                    ))
        return events

class RestrictedHoursRule(BehaviorRule):
    def __init__(self, rule_id: str, start_hour: int, end_hour: int):
        super().__init__(rule_id)
        self.start_hour = start_hour
        self.end_hour = end_hour

    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        events = []
        current_hour = datetime.now().hour
        is_restricted = False
        
        if self.start_hour < self.end_hour:
            is_restricted = self.start_hour <= current_hour < self.end_hour
        else:
            is_restricted = current_hour >= self.start_hour or current_hour < self.end_hour
            
        if is_restricted and tracks:
            events.append(BehaviorEvent(
                rule_id=self.rule_id,
                description=f"Activity during restricted hours",
                track_ids=[t["id"] for t in tracks],
                threshold_crossed=f"{self.start_hour}-{self.end_hour}",
                evidence={"current_hour": current_hour, "track_count": len(tracks)}
            ))
        return events

class MultiCrossingRule(BehaviorRule):
    def __init__(self, rule_id: str, line: Tuple[Tuple[float, float], Tuple[float, float]], time_window: float, count_threshold: int):
        super().__init__(rule_id)
        self.line = line
        self.time_window = time_window
        self.count_threshold = count_threshold
        self.crossings: List[float] = []

    def check(self, tracks: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        # Would rely on geofence engine events usually, or compute intersection here
        # Simplified logic for completeness
        return []

class BehaviorEngine:
    def __init__(self):
        self.rules: List[BehaviorRule] = []

    def register_rule(self, rule: BehaviorRule):
        self.rules.append(rule)

    def evaluate(self, tracks: List[Dict[str, Any]], geofences: List[Dict[str, Any]], frame_context: Dict[str, Any]) -> List[BehaviorEvent]:
        all_events = []
        for rule in self.rules:
            events = rule.check(tracks, frame_context)
            all_events.extend(events)
        return all_events
