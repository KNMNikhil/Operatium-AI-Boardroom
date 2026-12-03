import asyncio
from typing import Coroutine

from app.logger import logger

_running: set[asyncio.Task] = set()


def run_in_background(coro: Coroutine, name: str) -> None:
    # asyncio only keeps weak references to tasks, so hold one until it finishes.
    task = asyncio.create_task(coro, name=name)
    _running.add(task)
    task.add_done_callback(_finished)


def _finished(task: asyncio.Task) -> None:
    _running.discard(task)
    if not task.cancelled() and task.exception():
        logger.error("background_task_failed", task=task.get_name(), error=str(task.exception()))
