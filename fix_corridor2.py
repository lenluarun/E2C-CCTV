with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\geofence_engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Insert auto-create logic after "if rule_id not in self.rules:" line
old_code = """    def check_corridor_exit(self, rule_id: str, corridor: List[Tuple[float, float]],
                            track_history: List[Tuple[float, float]]) -> Tuple[bool, Optional[Dict]]:
        """Check if a track has exited a corridor zone."""
        if rule_id not in self.rules:
            return False, None

        rule = self.rules[rule_id]"""

new_code = """    def check_corridor_exit(self, rule_id: str, corridor: List[Tuple[float, float]],
                            track_history: List[Tuple[float, float]]) -> Tuple[bool, Optional[Dict]]:
        """Check if a track has exited a corridor zone."""
        if rule_id not in self.rules:
            # Auto-create the rule if it doesn't exist  
            from geofence_rule import GeofenceRule  # avoid circular import at module level
            rule = GeofenceRule(
                id=rule_id,
                name=rule_id,
                rule_type='corridor',
                coordinates=corridor,
                allowed_classes=[],
                severity='INFO',
                cooldown_seconds=30,
                enabled=True,
            )
            self.add_rule(rule)

        rule = self.rules[rule_id]"""

content = content.replace(old_code, new_code)

with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\geofence_engine.py', 'w', encoding='utf-8') as f:
    f.write(content)
print('Fixed check_corridor_exit auto-create')