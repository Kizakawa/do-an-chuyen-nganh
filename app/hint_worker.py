import argparse
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
import logging
import signal
import time

from app.config import get_settings
from app.database import SessionLocal
from app.heartbeat import HeartbeatThread, record_heartbeat
from app.hints.service import HintOrchestrationService


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)
_stop_requested = False


def _request_stop(signum: int, _frame: object) -> None:
    global _stop_requested
    logger.info("hint_worker_stop_requested signal=%s", signum)
    _stop_requested = True


def _safe_process_next(service: HintOrchestrationService) -> bool:
    try:
        return bool(service.process_next())
    except Exception:
        logger.exception("hint_worker_loop_error")
        return False


def run(*, once: bool, idle_seconds: float, concurrency: int | None = None) -> None:
    settings = get_settings()
    workers = max(
        1,
        concurrency
        if concurrency is not None
        else settings.hint_worker_concurrency,
    )
    service = HintOrchestrationService(SessionLocal, settings=settings)
    heartbeat: HeartbeatThread | None = None
    if not once:
        heartbeat = HeartbeatThread(
            "hint",
            {"status": "running", "workers": workers},
            interval_seconds=10.0,
            record_fn=record_heartbeat,
        )
        heartbeat.start()
    try:
        if once or workers == 1:
            while not _stop_requested:
                processed = _safe_process_next(service)
                if once:
                    return
                if not processed and not _stop_requested:
                    time.sleep(idle_seconds)
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                in_flight: set[Future[bool]] = set()
                while not _stop_requested or in_flight:
                    while not _stop_requested and len(in_flight) < workers:
                        in_flight.add(pool.submit(_safe_process_next, service))
                    if not in_flight:
                        break
                    done, in_flight = wait(in_flight, return_when=FIRST_COMPLETED)
                    any_processed = any(bool(f.result()) for f in done)
                    if not any_processed and not _stop_requested:
                        if in_flight:
                            more_done, in_flight = wait(in_flight, timeout=0.05)
                            if any(bool(f.result()) for f in more_done):
                                continue
                        time.sleep(idle_seconds)
    finally:
        if heartbeat is not None:
            heartbeat.stop()
        close_fn = getattr(service.adapter, "close", None)
        if callable(close_fn):
            close_fn()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Worker đa luồng tạo gợi ý AI từ hàng đợi PostgreSQL"
    )
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--idle-seconds", type=float, default=1.0)
    parser.add_argument(
        "--concurrency",
        type=int,
        default=None,
        help="Số luồng gọi LLM song song (mặc định đọc từ HINT_WORKER_CONCURRENCY)",
    )
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, _request_stop)
    signal.signal(signal.SIGINT, _request_stop)
    logger.info(
        "hint_worker_started once=%s concurrency=%s", args.once, args.concurrency
    )
    run(once=args.once, idle_seconds=args.idle_seconds, concurrency=args.concurrency)


if __name__ == "__main__":
    main()
