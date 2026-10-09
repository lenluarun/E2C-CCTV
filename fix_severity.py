with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\behavior_rules.py', 'r') as f:
    content = f.read()
content = content.replace('severity = "high" if triggered else "medium"', 'severity = "medium" if triggered else "low"')
with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\behavior_rules.py', 'w') as f:
    f.write(content)
print('Done')