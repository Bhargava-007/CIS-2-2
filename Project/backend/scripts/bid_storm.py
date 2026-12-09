"""Concurrent bidding load and invariant verification CLI.

Usage:
    uv run python scripts/bid_storm.py --base-url http://localhost:8000
"""

from __future__ import annotations

import argparse
import itertools
import random
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime, timedelta

import httpx


def _create_client(base_url: str) -> httpx.Client:
    return httpx.Client(base_url=base_url.rstrip("/"), timeout=15.0)


def _register_user(client: httpx.Client, email: str, name: str) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": name, "password": "bid-storm-password-123"},
    )
    if resp.status_code not in (200, 201):
        raise RuntimeError(f"Failed to register {email}: {resp.status_code} {resp.text}")


def run_bid_storm(base_url: str, num_bids: int = 50, num_bidders: int = 10) -> bool:
    run_id = uuid.uuid4().hex[:8]
    seller_client = _create_client(base_url)
    _register_user(seller_client, f"storm-seller-{run_id}@example.com", "Storm Seller")

    start_price = 100_000
    min_increment = 10_000
    end_time = (datetime.now(UTC) + timedelta(hours=2)).isoformat()

    auction_resp = seller_client.post(
        "/api/v1/auctions",
        json={
            "title": f"Bid Storm Test Item {run_id}",
            "description": "Automated concurrency verification item.",
            "category": "Watches",
            "start_price": start_price,
            "min_increment": min_increment,
            "end_time": end_time,
        },
    )
    if auction_resp.status_code != 201:
        raise RuntimeError(
            f"Failed to create auction: {auction_resp.status_code} {auction_resp.text}"
        )
    auction_id = auction_resp.json()["id"]

    bidder_clients: list[httpx.Client] = []
    for idx in range(num_bidders):
        c = _create_client(base_url)
        _register_user(c, f"storm-bidder-{run_id}-{idx}@example.com", f"Bidder {idx}")
        bidder_clients.append(c)

    rng = random.Random(42)
    candidate_amounts = [
        start_price + i * min_increment + rng.randint(0, min_increment - 1)
        for i in range(1, num_bids + 1)
    ]
    rng.shuffle(candidate_amounts)

    accepted: list[tuple[int, int]] = []  # (bid_count, amount)
    rejected = 0
    unexpected_errors: list[str] = []

    def submit(idx: int, amount: int) -> tuple[int, int | None, int | None, str | None]:
        c = bidder_clients[idx % len(bidder_clients)]
        r = c.post(f"/api/v1/auctions/{auction_id}/bids", json={"amount": amount})
        if r.status_code == 201:
            data = r.json()
            return (201, int(data["bid_count"]), int(data["amount"]), None)
        if r.status_code in (409, 422):
            return (r.status_code, None, None, None)
        return (r.status_code, None, None, r.text)

    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(submit, i, amt) for i, amt in enumerate(candidate_amounts)]
        for fut in as_completed(futures):
            status_code, bid_count, amt, err = fut.result()
            if status_code == 201 and bid_count is not None and amt is not None:
                accepted.append((bid_count, amt))
            elif status_code in (409, 422):
                rejected += 1
            else:
                unexpected_errors.append(f"HTTP {status_code}: {err}")

    detail = seller_client.get(f"/api/v1/auctions/{auction_id}").json()
    accepted.sort(key=lambda pair: pair[0])

    invariants_ok = True
    if unexpected_errors:
        print(f"FAIL: {len(unexpected_errors)} unexpected errors: {unexpected_errors[:3]}")
        invariants_ok = False
    if not accepted:
        print("FAIL: zero bids accepted")
        invariants_ok = False
    else:
        max_accepted = max(amt for _, amt in accepted)
        if detail["current_price"] != max_accepted:
            print(f"FAIL: current_price={detail['current_price']} != max_accepted={max_accepted}")
            invariants_ok = False
        if detail["bid_count"] != len(accepted):
            print(f"FAIL: bid_count={detail['bid_count']} != len(accepted)={len(accepted)}")
            invariants_ok = False
        for prev, curr in itertools.pairwise(accepted):
            if curr[1] <= prev[1]:
                print(f"FAIL: non-increasing accepted bids: {prev} -> {curr}")
                invariants_ok = False
                break

    print(
        f"Bid Storm Summary ({base_url}): "
        f"total={num_bids} accepted={len(accepted)} rejected={rejected} "
        f"final_price={detail['current_price']} bid_count={detail['bid_count']} "
        f"result={'PASS' if invariants_ok else 'FAIL'}"
    )
    return invariants_ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Run concurrent bid storm against Gavel API")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Target API base URL")
    parser.add_argument("--bids", type=int, default=50, help="Number of concurrent bids")
    parser.add_argument("--bidders", type=int, default=10, help="Number of distinct bidders")
    args = parser.parse_args()

    ok = run_bid_storm(args.base_url, num_bids=args.bids, num_bidders=args.bidders)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
