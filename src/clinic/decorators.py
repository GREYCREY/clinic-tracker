import functools
import logging
import time
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

def timed(func: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            r = func(*args, **kwargs)
            return r
        finally:
           end = time.perf_counter()
           duration = round(end - start, ndigits=3)
           logger.info("Функция %d выполнилась за %s", func.__qualname__, duration )
    return wrapper

def retry(times: int, latency: float) -> Callable[..., Any]:
    if times < 1:
        raise ValueError("times должен быть >= 1")

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except Exception:
                    if attempt == times:
                        raise
                    time.sleep(latency)
        return wrapper
    return decorator
