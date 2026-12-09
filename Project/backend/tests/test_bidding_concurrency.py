import itertools
import random
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime, timedelta

from app.core.db import get_engine, get_session_factory
from app.main import create_app
from app.models.auction import Auction
from app.models.bid import Bid
from app.workers.sweeper import run_sweep_once
from fastapi.testclient import TestClient
from sqlalchemy import asc, select, text


def test_50_concurrent_bids_preserve_invariants(client: TestClient) -> None:
    seller = client.post(
        "/api/v1/auth/register",
        json={
            "email": "concseller@example.com",
            "display_name": "Concurrent Seller",
            "password": "strong-password-123",
        },
    )
    assert seller.status_code == 201

    start_price = 100_000
    min_increment = 10_000
    auction_resp = client.post(
        "/api/v1/auctions",
        json={
            "title": "Concurrency Chronometer",
            "description": "High-demand timepiece for concurrent bid verification.",
            "category": "Watches",
            "start_price": start_price,
            "min_increment": min_increment,
            "end_time": (datetime.now(UTC) + timedelta(hours=3)).isoformat(),
        },
    )
    assert auction_resp.status_code == 201
    auction_id = auction_resp.json()["id"]

    app = create_app()
    num_bidders = 10
    bidder_cookies: list[dict[str, str]] = []
    for idx in range(num_bidders):
        c = TestClient(app)
        reg = c.post(
            "/api/v1/auth/register",
            json={
                "email": f"concbidder{idx}@example.com",
                "display_name": f"Bidder {idx}",
                "password": "strong-password-123",
            },
        )
        assert reg.status_code == 201
        bidder_cookies.append(dict(c.cookies))

    rng = random.Random(12345)
    amounts = [
        start_price + i * min_increment + rng.randint(0, min_increment - 1) for i in range(1, 51)
    ]
    rng.shuffle(amounts)

    accepted: list[tuple[int, int]] = []
    lock = threading.Lock()

    def fire_bid(idx: int, amount: int) -> None:
        local_client = TestClient(app)
        for k, v in bidder_cookies[idx % num_bidders].items():
            local_client.cookies.set(k, v)
        resp = local_client.post(
            f"/api/v1/auctions/{auction_id}/bids",
            json={"amount": amount},
        )
        assert resp.status_code in (201, 409, 422), resp.text
        if resp.status_code == 201:
            data = resp.json()
            with lock:
                accepted.append((int(data["bid_count"]), int(data["amount"])))

    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = [pool.submit(fire_bid, idx, amt) for idx, amt in enumerate(amounts)]
        for fut in as_completed(futures):
            fut.result()

    assert len(accepted) >= 1
    accepted.sort(key=lambda pair: pair[0])

    # Invariant 1: accepted bids in order are strictly increasing
    for prev, curr in itertools.pairwise(accepted):
        assert curr[1] > prev[1]
        assert curr[0] == prev[0] + 1

    # Invariant 2: final current_price == max accepted bid, bid_count == len(accepted)
    with get_session_factory()() as db:
        auction = db.scalar(select(Auction).where(Auction.id == uuid.UUID(auction_id)))
        assert auction is not None
        max_bid = max(amt for _, amt in accepted)
        assert auction.current_price == max_bid
        assert auction.bid_count == len(accepted)

        db_bids = db.scalars(
            select(Bid).where(Bid.auction_id == auction.id).order_by(asc(Bid.amount))
        ).all()
        assert len(db_bids) == len(accepted)
        assert [b.amount for b in db_bids] == [amt for _, amt in accepted]

    # Expire and close; assert exactly one winner matching max bid
    with get_engine().begin() as conn:
        conn.execute(
            text(
                "UPDATE auctions SET starts_at = now() - interval '2 hours', "
                "end_time = now() - interval '1 second' WHERE id = :id"
            ),
            {"id": uuid.UUID(auction_id)},
        )
    assert run_sweep_once() == 1

    with get_session_factory()() as db:
        closed = db.scalar(select(Auction).where(Auction.id == uuid.UUID(auction_id)))
        assert closed is not None
        assert closed.status == "ended"
        assert closed.winning_amount == max_bid
        assert closed.winner_id is not None


def test_two_sweepers_close_auction_exactly_once(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "sweepseller@example.com",
            "display_name": "Sweep Seller",
            "password": "strong-password-123",
        },
    )
    auction_id = client.post(
        "/api/v1/auctions",
        json={
            "title": "Sweeper Test Vase",
            "description": "Hand-thrown stoneware vase for sweeper lock test.",
            "category": "Ceramics",
            "start_price": 50_000,
            "min_increment": 5_000,
            "end_time": (datetime.now(UTC) + timedelta(hours=2)).isoformat(),
        },
    ).json()["id"]

    with get_engine().begin() as conn:
        conn.execute(
            text(
                "UPDATE auctions SET starts_at = now() - interval '2 hours', "
                "end_time = now() - interval '2 seconds' WHERE id = :id"
            ),
            {"id": uuid.UUID(auction_id)},
        )

    barrier = threading.Barrier(2)

    def run_sweeper() -> int:
        barrier.wait()
        return run_sweep_once()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(run_sweeper)
        f2 = pool.submit(run_sweeper)
        counts = [f1.result(), f2.result()]

    assert sum(counts) == 1

    with get_session_factory()() as db:
        closed = db.scalar(select(Auction).where(Auction.id == uuid.UUID(auction_id)))
        assert closed is not None
        assert closed.status == "ended"
        assert closed.winner_id is None
        assert closed.winning_amount is None
