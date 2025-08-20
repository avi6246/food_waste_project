
from datetime import datetime

def predict_safe(food_type: str, cooked_time_str: str, ambient_temp_c: float = 28.0):
    try:
        cooked = datetime.fromisoformat(cooked_time_str)
    except Exception:
        return False, 'Invalid time'
    
    hours = (datetime.now() - cooked).total_seconds() / 3600.0
    limit = 6.0
    ft = (food_type or '').lower()
    
    if any(x in ft for x in ['chicken', 'meat', 'fish', 'egg', 'dairy', 'milk', 'paneer', 'curd']):
        limit = 4.0
    if ambient_temp_c > 32:
        limit -= 1.0
    
    safe = hours <= limit
    reason = f"{hours:.1f} hrs since cooked; limit {limit} hrs"
    return safe, reason