with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\geofence_engine.py', 'r') as f:
    content = f.read()

# Add _track_zone_dwell and _alert_cooldown initialization in GeofenceEngine.__init__
old_init = "class GeofenceEngine:\n    \"\"\"Manages multiple geofence rules and evaluates them per frame.\"\"\"\n\n    def __init__(self):\n        self.rules: Dict[str, GeofenceRule] = {}"

new_init = "class GeofenceEngine:\n    \"\"\"Manages multiple geofence rules and evaluates them per frame.\"\"\"\n\n    def __init__(self):\n        self.rules: Dict[str, GeofenceRule] = {}\n        self._track_zone_dwell: Dict[str, Dict[str, float]] = {}\n        self._alert_cooldown: Dict[str, float] = {}"

content = content.replace(old_init, new_init)

with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\geofence_engine.py', 'w') as f:
    f.write(content)
print('Fixed GeofenceEngine init attributes')