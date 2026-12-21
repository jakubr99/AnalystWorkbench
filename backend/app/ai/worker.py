"""Wątek roboczy operacji AI (ADR-20) — startuje w `lifespan` aplikacji, gdy `AWB_AI_WORKER=true`.

Co `AWB_AI_WORKER_INTERVAL_S` pobiera zadanie z kolejki (`ai_operations`, SKIP LOCKED) i wykonuje je we własnej
sesji: najpierw krótka transakcja „w toku” (widoczna dla interfejsu), potem potok w osobnej transakcji.
Ten sam wątek wysyła zadania z outboxu integracji (ADR-30): jedno zadanie = jedna transakcja z blokadą wiersza.
"""

import logging
import threading
import time

from app.config import get_settings
from app.db import SessionLocal

log = logging.getLogger(__name__)

STALE_SWEEP_S = 60


class Worker:
    def __init__(self) -> None:
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _sweep(self) -> None:
        from app.services.ai_operations import fail_stale

        with SessionLocal.begin() as session:
            failed = fail_stale(session)
        if failed:
            log.warning("Przerwane operacje AI oznaczone jako błąd: %s", failed)

    def start(self) -> None:
        self._sweep()
        self._thread = threading.Thread(target=self._loop, name="awb-ai-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)

    def tick(self) -> bool:
        """Jedno zadanie; True, gdy coś wykonano."""
        from app.models import AiOperation
        from app.services.ai_operations import claim_next, run_operation

        with SessionLocal.begin() as session:
            op = claim_next(session)
            op_id = op.id if op else None
        if op_id is None:
            return False
        with SessionLocal.begin() as session:
            # Blokada wiersza na cały potok: znak, że operacja ma żywego wykonawcę (`fail_stale` ją pomija).
            run_operation(session, session.get(AiOperation, op_id, with_for_update=True))
        return True

    def tick_outbox(self) -> bool:
        """Jedno zadanie wysyłki do systemu zewnętrznego; True, gdy coś wykonano."""
        from app.services.outbox import run_next

        with SessionLocal.begin() as session:
            return run_next(session) is not None

    def _loop(self) -> None:
        interval = get_settings().ai_worker_interval_s
        last_sweep = time.monotonic()
        while not self._stop.is_set():
            try:
                # Co minutę: operacje „w toku” porzucone przez restart innej instancji albo wycofaną transakcję.
                if time.monotonic() - last_sweep > STALE_SWEEP_S:
                    last_sweep = time.monotonic()
                    self._sweep()
                ai = self.tick()
                if self.tick_outbox() or ai:
                    continue
            except Exception:  # noqa: BLE001 — wątek nie może zginąć po błędzie jednego zadania
                log.exception("Błąd wątku roboczego AI")
            self._stop.wait(interval)
