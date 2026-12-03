import functools
import logging
import time

log = logging.getLogger(__name__)


def retry(attempts: int = 3, base_delay: float = 1.5):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    if attempt == attempts:
                        break
                    delay = base_delay * (2 ** (attempt - 1))
                    log.warning(
                        '%s failed (attempt %d/%d): %s. Retrying in %.1fs',
                        fn.__name__, attempt, attempts, e, delay,
                    )
                    time.sleep(delay)
            raise last_error

        return wrapper

    return decorator