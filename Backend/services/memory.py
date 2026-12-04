import threading
from collections import defaultdict

MAX_MESSAGES = 20        # 10 question/answer pairs per session
MAX_SESSIONS = 500       # oldest sessions are dropped first

_lock = threading.Lock()
_sessions: dict[str, list[dict]] = defaultdict(list)


def get_history(session_id: str) -> list[dict]:
    with _lock:
        return list(_sessions[session_id])


def add_turn(session_id: str, question: str, answer: str) -> None:
    with _lock:
        history = _sessions[session_id]
        history.append({'role': 'user', 'content': question})
        history.append({'role': 'assistant', 'content': answer})
        if len(history) > MAX_MESSAGES:
            del history[:-MAX_MESSAGES]
        while len(_sessions) > MAX_SESSIONS:
            _sessions.pop(next(iter(_sessions)))


def clear(session_id: str) -> None:
    with _lock:
        _sessions.pop(session_id, None)