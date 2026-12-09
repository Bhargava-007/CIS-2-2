"""Concurrent bidding load and invariant verification CLI.

Usage:
    uv run python scripts/bid_storm.py --base-url http://localhost:8000
    uv run python scripts/bid_storm.py --base-url http://localhost --mode sequential --bids 50
"""

from __future__ import annotations

import argparse
import contextlib
import itertools
import random
import sys
import time
import uuid
from collections import Counter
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


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    idx = min(
        len(sorted_values) - 1,
        max(0, round((pct / 100.0) * (len(sorted_values) - 1))),
    )
    return sorted_values[idx]


def run_bid_storm(
    base_url: str,
    num_bids: int = 50,
    num_bidders: int = 10,
    mode: str = "sequential",
) -> bool:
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

    accepted: list[tuple[int, int]] = []  # (bid_count, amount)
    rejected_reasons: Counter[str] = Counter()
    latencies_ms: list[float] = []
    unexpected_errors: list[str] = []

    def submit_amount(
        c: httpx.Client, amount: int
    ) -> tuple[int, int | None, int | None, str | None, float]:
        t0 = time.perf_counter()
        r = c.post(f"/api/v1/auctions/{auction_id}/bids", json={"amount": amount})
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if r.status_code == 201:
            data = r.json()
            return (201, int(data["bid_count"]), int(data["amount"]), None, elapsed_ms)
        if r.status_code in (409, 422):
            code = "REJECTED"
            with contextlib.suppress(Exception):
                code = str(r.json()["error"]["code"])
            return (r.status_code, None, None, code, elapsed_ms)
        return (r.status_code, None, None, r.text, elapsed_ms)

    if mode == "sequential":
        bids_per_worker = max(1, num_bids // num_bidders)

        def worker_seq(
            worker_idx: int,
        ) -> list[tuple[int, int | None, int | None, str | None, float]]:
            c = bidder_clients[worker_idx]
            results: list[tuple[int, int | None, int | None, str | None, float]] = []
            for _ in range(bids_per_worker):
                state = c.get(f"/api/v1/auctions/{auction_id}/state").json()
                next_amt = (
                    start_price
                    if int(state["bid_count"]) == 0
                    else int(state["current_price"]) + min_increment
                )
                results.append(submit_amount(c, next_amt))
            return results

        with ThreadPoolExecutor(max_workers=num_bidders) as pool:
            futures = [pool.submit(worker_seq, i) for i in range(num_bidders)]
            for fut in as_completed(futures):
                for status_code, bid_count, amt, code_or_err, elapsed in fut.result():
                    latencies_ms.append(elapsed)
                    if status_code == 201 and bid_count is not None and amt is not None:
                        accepted.append((bid_count, amt))
                    elif status_code in (409, 422):
                        rejected_reasons[code_or_err or "REJECTED"] += 1
                    else:
                        unexpected_errors.append(f"HTTP {status_code}: {code_or_err}")
    else:
        rng = random.Random(42)
        candidate_amounts = [
            start_price + i * min_increment + rng.randint(0, min_increment - 1)
            for i in range(1, num_bids + 1)
        ]
        rng.shuffle(candidate_amounts)

        with ThreadPoolExecutor(max_workers=16) as pool:
            futures_rand = [
                pool.submit(submit_amount, bidder_clients[i % num_bidders], amt)
                for i, amt in enumerate(candidate_amounts)
            ]
            for fut_rand in as_completed(futures_rand):
                status_code, bid_count, amt, code_or_err, elapsed = fut_rand.result()
                latencies_ms.append(elapsed)
                if status_code == 201 and bid_count is not None and amt is not None:
                    accepted.append((bid_count, amt))
                elif status_code in (409, 422):
                    rejected_reasons[code_or_err or "REJECTED"] += 1
                else:
                    unexpected_errors.append(f"HTTP {status_code}: {code_or_err}")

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

    latencies_ms.sort()
    p50 = _percentile(latencies_ms, 50)
    p95 = _percentile(latencies_ms, 95)
    rej_summary = ", ".join(f"{k}={v}" for k, v in sorted(rejected_reasons.items())) or "none"

    print(
        f"Bid Storm ({mode}, {base_url}): "
        f"total={len(latencies_ms)} accepted={len(accepted)} rejected=({rej_summary}) "
        f"p50={p50:.1f}ms p95={p95:.1f}ms "
        f"final_price={detail['current_price']} bid_count={detail['bid_count']} "
        f"result={'PASS' if invariants_ok else 'FAIL'}"
    )
    return invariants_ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Run concurrent bid storm against Gavel API")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Target API base URL")
    parser.add_argument("--bids", type=int, default=50, help="Number of concurrent bids")
    parser.add_argument("--bidders", type=int, default=10, help="Number of distinct bidders")
    parser.add_argument(
        "--mode",
        choices=["sequential", "random"],
        default="sequential",
        help="Bid generation mode",
    )
    args = parser.parse_args()

    ok = run_bid_storm(
        args.base_url,
        num_bids=args.bids,
        num_bidders=args.bidders,
        mode=args.mode,
    )
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
