import uuid
from datetime import UTC, datetime, timedelta

from app.core.db import get_engine, get_session_factory
from app.models.auction import Auction
from fastapi.testclient import TestClient
from sqlalchemy import select, text


def _register_and_login(client: TestClient, email: str, name: str) -> str:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": name, "password": "strong-password-123"},
    )
    assert resp.status_code == 201
    return str(resp.json()["id"])


def _login(client: TestClient, email: str) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password-123"},
    )
    assert resp.status_code == 200


def _create_auction(client: TestClient, hours: int = 2) -> str:
    resp = client.post(
        "/api/v1/auctions",
        json={
            "title": "Vintage Omega Seamaster",
            "description": "Automatic mechanical watch from 1966 in crisp condition.",
            "category": "Watches",
            "start_price": 100_000,
            "min_increment": 10_000,
            "end_time": (datetime.now(UTC) + timedelta(hours=hours)).isoformat(),
        },
    )
    assert resp.status_code == 201
    return str(resp.json()["id"])


def test_bid_rejection_rules(client: TestClient) -> None:
    _register_and_login(client, "seller@example.com", "Seller One")
    auction_id = _create_auction(client)

    # Not found
    not_found = client.post(
        f"/api/v1/auctions/{uuid.uuid4()}/bids",
        json={"amount": 100_000},
    )
    assert not_found.status_code == 404
    assert not_found.json()["error"]["code"] == "AUCTION_NOT_FOUND"

    # Seller cannot bid on own item
    own_bid = client.post(
        f"/api/v1/auctions/{auction_id}/bids",
        json={"amount": 100_000},
    )
    assert own_bid.status_code == 403
    assert own_bid.json()["error"]["code"] == "SELLER_CANNOT_BID"

    # Register bidder 1
    client.post("/api/v1/auth/logout")
    _register_and_login(client, "bidder1@example.com", "Bidder One")

    # First bid below start_price rejected
    low_first = client.post(
        f"/api/v1/auctions/{auction_id}/bids",
        json={"amount": 90_000},
    )
    assert low_first.status_code == 422
    assert low_first.json()["error"]["code"] == "BID_TOO_LOW"
    assert low_first.json()["error"]["details"]["minimum_bid"] == 100_000

    # Valid first bid at start_price accepted
    first_ok = client.post(
        f"/api/v1/auctions/{auction_id}/bids",
        json={"amount": 100_000},
    )
    assert first_ok.status_code == 201
    assert first_ok.json()["current_price"] == 100_000
    assert first_ok.json()["bid_count"] == 1

    # Already highest bidder rejected
    self_outbid = client.post(
        f"/api/v1/auctions/{auction_id}/bids",
        json={"amount": 110_000},
    )
    assert self_outbid.status_code == 409
    assert self_outbid.json()["error"]["code"] == "ALREADY_HIGHEST_BIDDER"

    # Register bidder 2
    client.post("/api/v1/auth/logout")
    _register_and_login(client, "bidder2@example.com", "Bidder Two")

    # Subsequent bid below current_price + min_increment rejected
    low_second = client.post(
        f"/api/v1/auctions/{auction_id}/bids",
        json={"amount": 105_000},
    )
    assert low_second.status_code == 422
    assert low_second.json()["error"]["code"] == "BID_TOO_LOW"
    assert low_second.json()["error"]["details"]["minimum_bid"] == 110_000

    # Valid second bid accepted
    second_ok = client.post(
        f"/api/v1/auctions/{auction_id}/bids",
        json={"amount": 110_000},
    )
    assert second_ok.status_code == 201
    assert second_ok.json()["bid_count"] == 2

    # Check state endpoint
    state = client.get(f"/api/v1/auctions/{auction_id}/state").json()
    assert state["current_price"] == 110_000
    assert state["is_leading"] is True
    assert state["status"] == "live"


def test_anti_sniping_extends_end_time(client: TestClient) -> None:
    _register_and_login(client, "snipeseller@example.com", "Snipe Seller")
    auction_id = _create_auction(client)

    # Move end_time to 60 seconds from DB now()
    with get_engine().begin() as conn:
        conn.execute(
            text("UPDATE auctions SET end_time = now() + interval '60 seconds' WHERE id = :id"),
            {"id": uuid.UUID(auction_id)},
        )

    with get_session_factory()() as db:
        before_end = db.scalar(select(Auction.end_time).where(Auction.id == uuid.UUID(auction_id)))
    assert before_end is not None

    client.post("/api/v1/auth/logout")
    _register_and_login(client, "sniper@example.com", "Sniper Bidder")
    resp = client.post(
        f"/api/v1/auctions/{auction_id}/bids",
        json={"amount": 100_000},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["extended"] is True
    assert data["extended_count"] == 1
    after_end = datetime.fromisoformat(data["end_time"])
    assert (after_end - before_end) == timedelta(seconds=120)


def test_lazy_close_on_expired_auction(client: TestClient) -> None:
    _register_and_login(client, "lazyseller@example.com", "Lazy Seller")
    auction_id = _create_auction(client)

    client.post("/api/v1/auth/logout")
    bidder_id = _register_and_login(client, "lazybidder@example.com", "Lazy Bidder")
    assert (
        client.post(f"/api/v1/auctions/{auction_id}/bids", json={"amount": 100_000}).status_code
        == 201
    )

    # Expire auction in DB
    with get_engine().begin() as conn:
        conn.execute(
            text(
                "UPDATE auctions SET starts_at = now() - interval '2 hours', "
                "end_time = now() - interval '5 seconds' WHERE id = :id"
            ),
            {"id": uuid.UUID(auction_id)},
        )

    # Bid attempt lazy-closes and rejects with AUCTION_ENDED
    client.post("/api/v1/auth/logout")
    _register_and_login(client, "late@example.com", "Late Bidder")
    late = client.post(
        f"/api/v1/auctions/{auction_id}/bids",
        json={"amount": 120_000},
    )
    assert late.status_code == 409
    assert late.json()["error"]["code"] == "AUCTION_ENDED"

    detail = client.get(f"/api/v1/auctions/{auction_id}").json()
    assert detail["status"] == "ended"
    assert detail["winning_amount"] == 100_000
    assert detail["winner_name"] == "Lazy B."

    with get_session_factory()() as db:
        auc = db.scalar(select(Auction).where(Auction.id == uuid.UUID(auction_id)))
        assert auc is not None
        assert str(auc.winner_id) == bidder_id
