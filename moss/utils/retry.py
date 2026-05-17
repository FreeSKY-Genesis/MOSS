import time
from functools import wraps


def retry(times: int = 3, sleep_sec: float = 1.0):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            last_exc = None

            for _ in range(times):
                try:
                    return fn(*args, **kwargs)
                except Exception as exc:
                    last_exc = exc
                    time.sleep(sleep_sec)

            raise last_exc

        return wrapper

    return deco