from cache import invalidate_user, set_user_tickets, get_user_tickets
from logging_config import logger


def test_cache_stores_and_distinguishes_users():
    invalidate_user(101)
    invalidate_user(102)
    set_user_tickets(101, [{"id": 1, "title": "User 101"}])
    set_user_tickets(102, [{"id": 2, "title": "User 102"}])
    assert get_user_tickets(101)[0]["title"] == "User 101"
    assert get_user_tickets(102)[0]["title"] == "User 102"
    invalidate_user(101)
    assert get_user_tickets(101) is None


def test_cache_invalidation_removes_entry():
    set_user_tickets(103, [{"id": 3}])
    invalidate_user(103)
    assert get_user_tickets(103) is None


def test_application_logger_writes_real_log(tmp_path):
    logger.info("Pytest logging verification")
    log_path = __file__.replace("tests/test_logging_cache.py", "logs/application.log")
    assert "Pytest logging verification" in open(log_path, "r", encoding="utf-8").read()
