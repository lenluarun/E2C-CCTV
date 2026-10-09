with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\anpr_normalization.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the regex pattern - use separate patterns
old_relaxed = """_RELAXED_PATTERN = re.compile(r"^([A-Z]{2})?([0-9]{1,3})?([A-Z]{1,3})?([0-9]{1,4})?([A-Z])?$|^([0-9]{2})([A-Z])([0-9]{3,4})([A-Z])$")"""

new_relaxed = """_RELAXED_PATTERN = re.compile(r"^([A-Z]{2})?([0-9]{1,3})?([A-Z]{1,3})?([0-9]{1,4})?([A-Z])?$")"""

content = content.replace(old_relaxed, new_relaxed)

# Fix the return logic - remove the combined pattern check, use separate check
old_return = """if _RELAXED_PATTERN.match(plate_text):
        # Additional check: must have at least digits + letters combination
        has_digits = any(c.isdigit() for c in plate_text)
        has_letters = any(c.isalpha() for c in plate_text)
        if has_digits and has_letters and len(plate_text) >= 6:
            return True
        # Defence format check: 03D153274M (2digits+letter+digits+letter)
        if re.match(r"^[0-9]{2}[A-Z][0-9]{3,4}[A-Z]$", plate_text):
            return True
        return False"""

new_return = """if _RELAXED_PATTERN.match(plate_text):
        # Additional check: must have at least digits + letters combination
        has_digits = any(c.isdigit() for c in plate_text)
        has_letters = any(c.isalpha() for c in plate_text)
        if has_digits and has_letters and len(plate_text) >= 6:
            return True
        # Defence format check: 03D153274M pattern (2digits + letter + 3-4digits + letter)
        defence_pattern = re.compile(r"^[0-9]{2}[A-Z][0-9]{3,4}[A-Z]$")
        if defence_pattern.match(plate_text):
            return True
        return False"""

content = content.replace(old_return, new_return)

with open(r'C:\Users\arune\Documents\github_f\CCTV SURVILENCE\backend\app\analytics\anpr_normalization.py', 'w', encoding='utf-8') as f:
    f.write(content)
print('Fixed ANPR normalization')