import time

CACHE_TTL_SECONDS = 300
ticket_cache: dict[int, tuple[float, list]] = {}

def get_user_tickets(user_id: int):
    entry = ticket_cache.get(user_id)
    if not entry:
        return None
    expires_at, data = entry
    if expires_at < time.time():
        ticket_cache.pop(user_id, None)
        return None
    return data

def set_user_tickets(user_id: int, data: list):
    ticket_cache[user_id] = (time.time() + CACHE_TTL_SECONDS, data)

def invalidate_user(user_id: int):
    ticket_cache.pop(user_id, None)
