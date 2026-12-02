"""Cooperative cancellation for owned verification CLIs only."""
import signal
import threading
from contextlib import contextmanager


class VerificationCancelled(BaseException):
    def __init__(self, operation, dispatched):
        super().__init__('verification_cancelled')
        self.operation = operation
        self.dispatched = dispatched


class VerificationCancellation:
    def __init__(self):
        self.signum = None
        self.phase = None
        self.depth = 0
        self.previous = {}

    def receive(self, signum, frame):
        if self.signum is None:
            self.signum = signum

    def checkpoint(self, operation, dispatched=False):
        if self.signum is not None and not self.depth:
            if self.phase is None:
                self.phase = operation
            raise VerificationCancelled(operation, dispatched)

    @contextmanager
    def defer(self):
        self.depth += 1
        try:
            yield
        finally:
            self.depth -= 1

    def apply(self, result):
        if self.signum is not None:
            result.update(status='ERROR', reason='cancelled', cancellation={
                'signal': self.signum, 'phase': self.phase or 'cleanup',
            })

    def __enter__(self):
        if threading.current_thread() is not threading.main_thread():
            raise RuntimeError('verification_signal_main_thread_required')
        if self.previous:
            raise RuntimeError('verification_signal_scope_active')
        try:
            for signum in (signal.SIGTERM, signal.SIGINT):
                self.previous[signum] = signal.getsignal(signum)
                signal.signal(signum, self.receive)
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *exc):
        try:
            for signum, previous in self.previous.items():
                signal.signal(signum, previous)
        finally:
            self.previous.clear()
