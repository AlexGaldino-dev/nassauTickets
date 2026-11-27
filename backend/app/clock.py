"""Relógio injetável: permite simular horários (testes e simulação de um dia)."""
import contextvars
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

_override = contextvars.ContextVar("clock_override", default=None)


class Clock:
    def __init__(self, offset_hours: int = -3):
        self.tz = timezone(timedelta(hours=offset_hours))  # Recife: UTC-3, sem horário de verão

    def configure(self, offset_hours: int):
        self.tz = timezone(timedelta(hours=offset_hours))

    def now(self) -> datetime:
        """Data/hora local (naive) com resolução de segundos."""
        fixo = _override.get()
        if fixo is not None:
            return fixo
        return datetime.now(self.tz).replace(tzinfo=None, microsecond=0)

    def set_override(self, dt):
        _override.set(dt)

    @contextmanager
    def fixed(self, dt: datetime):
        token = _override.set(dt)
        try:
            yield
        finally:
            _override.reset(token)


clock = Clock()
