import time

TIME_UP = "time budget exceeded"

MAX_SECONDS = 60           # wall-clock limit for one run
MAX_QUESTION_CHARS = 300   # longest question we accept
RECURSION_LIMIT = 10       # safety net on graph steps (this graph needs only 3)

# Output caps per model call. Reasoning tokens count too, so keep them generous.
PLAN_MAX_TOKENS = 800
SEARCH_MAX_TOKENS = 1500
WRITE_MAX_TOKENS = 2000


def make_deadline(seconds, now=None):
    if now is None:
        now = time.time()
    return now + seconds


def is_expired(deadline, now=None):
    if deadline is None:
        return False
    if now is None:
        now = time.time()
    return now > deadline