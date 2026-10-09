with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\geofence_engine.py', 'r') as f:
    content = f.read()

old_logic = """    if not crossed:
        return False

    if expected_direction == "lr":
        return abs(dot) > 0.5
    elif expected_direction == "rl":
        return dot < -0.5
    elif expected_direction == "tb":
        return abs(dot) > 0.5
    elif expected_direction == "bt":
        return dot < -0.5

    return crossed"""

new_logic = """    if not crossed:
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

    return crossed"""

content = content.replace(old_logic, new_logic)

with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\geofence_engine.py', 'w') as f:
    f.write(content)
print('Fixed directional crossing check')