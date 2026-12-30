from collections.abc import Callable
from datetime import UTC, datetime
import logging
import threading

from sqlalchemy.dialects.postgresql import insert

from app.database import SessionLocal
from app.models import WorkerHeartbeat


logger = logging.getLogger(__name__)


def record_heartbeat(worker_name: str, details: dict | None = None) -> None:
    now = datetime.now(UTC)
    statement = insert(WorkerHeartbeat).values(
        worker_name=worker_name, last_seen_at=now, details=details or {}
    )
    with SessionLocal.begin() as db:
        db.execute(
            statement.on_conflict_do_update(
                index_elements=[WorkerHeartbeat.worker_name],
                set_={"last_seen_at": now, "details": details or {}},
            )
        )


class HeartbeatThread:
    """Luồng nền ghi nhận heartbeat định kỳ độc lập với các tác vụ chấm bài/gọi LLM kéo dài."""

    def __init__(
        self,
        worker_name: str,
        details: dict | None = None,
        *,
        interval_seconds: float = 10.0,
        record_fn: Callable[[str, dict | None], None] = record_heartbeat,
    ) -> None:
        self.worker_name = worker_name
        self.details = details or {}
        self.interval_seconds = max(0.5, interval_seconds)
        self.record_fn = record_fn
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def _emit_once(self) -> None:
        try:
            self.record_fn(self.worker_name, self.details)
        except Exception:
            logger.exception("worker_heartbeat_failed worker=%s", self.worker_name)

    def _loop(self) -> None:
        while not self._stop_event.wait(self.interval_seconds):
            self._emit_once()

    def start(self) -> None:
        self._emit_once()
        self._thread = threading.Thread(
            target=self._loop,
            name=f"heartbeat-{self.worker_name}",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
