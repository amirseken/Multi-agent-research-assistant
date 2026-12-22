from app.budget import is_expired, make_deadline


def test_deadline_is_start_plus_seconds():
    assert make_deadline(60, now=1000.0) == 1060.0


def test_not_expired_before_the_deadline():
    assert not is_expired(1060.0, now=1059.9)


def test_expired_after_the_deadline():
    assert is_expired(1060.0, now=1060.1)


def test_no_deadline_never_expires():
    assert not is_expired(None, now=10**12)


def test_default_clock_is_used_when_now_is_missing():
    assert is_expired(make_deadline(-1))
    assert not is_expired(make_deadline(60))