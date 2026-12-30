import queue
from functools import partial

from config import log


class Bus:
    """백그라운드 스레드가 post()한 함수를 Tk 메인 스레드에서 drain()으로 실행한다."""

    def __init__(self):
        self._q = queue.Queue()

    def post(self, fn, *args, **kwargs):
        self._q.put(partial(fn, *args, **kwargs))

    def drain(self):
        while True:
            try:
                fn = self._q.get_nowait()
            except queue.Empty:
                return
            try:
                fn()
            except Exception as e:  # UI 작업 하나가 실패해도 전체가 죽지 않도록
                log(f"ui task error: {e!r}")
