import logging
import threading

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.db import get_session_factory
from app.models.auction import Auction
from app.services.bid_service import _finalize_auction_locked

logger = logging.getLogger(__name__)

SWEEPER_ADVISORY_LOCK_ID = 847291034


def run_sweep_once(factory: sessionmaker[Session] | None = None) -> int:
    """Close all due live auctions under a Postgres advisory lock."""
    session_factory = factory or get_session_factory()
    closed_count = 0

    with session_factory() as db:
        acquired = bool(
            db.scalar(
                text("SELECT pg_try_advisory_lock(:lock_id)"),
                {"lock_id": SWEEPER_ADVISORY_LOCK_ID},
            )
        )
        if not acquired:
            return 0

        try:
            due_ids = db.scalars(
                select(Auction.id).where(
                    Auction.status == "live",
                    Auction.end_time <= func.now(),
                )
            ).all()

            for auction_id in due_ids:
                auction = db.scalar(
                    select(Auction).where(Auction.id == auction_id).with_for_update()
                )
                if auction is not None and _finalize_auction_locked(db, auction):
                    closed_count += 1

            if closed_count > 0:
                db.commit()
                logger.info("Sweeper closed %d due auction(s)", closed_count)
            else:
                db.rollback()
        except Exception:
            db.rollback()
            logger.exception("Error during auction sweeper pass")
            raise
        finally:
            try:
                db.execute(
                    text("SELECT pg_advisory_unlock(:lock_id)"),
                    {"lock_id": SWEEPER_ADVISORY_LOCK_ID},
                )
                db.commit()
            except Exception:
                db.rollback()

    return closed_count


class AuctionSweeper:
    """Background daemon thread that periodically closes expired auctions."""

    def __init__(self, interval_seconds: int = 15) -> None:
        self.interval_seconds = max(1, interval_seconds)
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name="auction-sweeper", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    def _run_loop(self) -> None:
        while not self._stop_event.wait(timeout=self.interval_seconds):
            try:
                run_sweep_once()
            except Exception:
                logger.exception("Sweeper iteration failed")
