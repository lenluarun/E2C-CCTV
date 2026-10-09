with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\geofence_engine.py', 'r') as f:
    content = f.read()

# Replace the check_corridor_exit method to auto-create rule if not exists
old_method = "    def check_corridor_exit(self, rule_id: str, corridor: List[Tuple[float, float]],\n                            track_history: List[Tuple[float, float]]) -> Tuple[bool, Optional[Dict]]:\\n        \\\"\\\"\\\"Check if a track has exited a corridor zone.\\\"\\\"\\\"\\n        if rule_id not in self.rules:\n            return False, None\\n\\n        rule = self.rules[rule_id]"

new_method = "    def check_corridor_exit(self, rule_id: str, corridor: List[Tuple[float, float]],\n                            track_history: List[Tuple[float, float]]) -> Tuple[bool, Optional[Dict]]:\\n        \\\"\\\"\\\"Check if a track has exited a corridor zone.\\\"\\\"\\\"\\n        if rule_id not in self.rules:\n            # Auto-create the rule if it doesn't exist   \\n            from .geofence_rule import GeofenceRule  # avoid circular import\\n            rule = GeofenceRule(\\n                id=rule_id,\\n                name=rule_id,\\n                rule_type='corridor',\\n                coordinates=corridor,\\n                allowed_classes=[],\\n                severity='INFO',\\n                cooldown_seconds=30,\\n                enabled=True,\\n            )\\n            self.add_rule(rule)\\n\\n        rule = self.rules[rule_id]"

content = content.replace(old_method, new_method)

with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\geofence_engine.py', 'w') as f:
    f.write(content)
print('Fixed check_corridor_exit auto-create rule')