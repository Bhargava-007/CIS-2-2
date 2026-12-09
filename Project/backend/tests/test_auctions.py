from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient


def _register_and_login(client: TestClient, email: str, name: str) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": name, "password": "strong-password-123"},
    )
    assert resp.status_code == 201


def _future(hours: int) -> str:
    return (datetime.now(UTC) + timedelta(hours=hours)).isoformat()


def test_create_auction_validation(client: TestClient) -> None:
    _register_and_login(client, "seller@example.com", "Vikram Rao")

    too_short = client.post(
        "/api/v1/auctions",
        json={
            "title": "Seiko Chronograph",
            "description": "Vintage mechanical chronograph in good condition.",
            "category": "Watches",
            "start_price": 500_000,
            "min_increment": 25_000,
            "end_time": (datetime.now(UTC) + timedelta(minutes=30)).isoformat(),
        },
    )
    assert too_short.status_code == 422
    assert too_short.json()["error"]["code"] == "INVALID_DURATION"

    too_long = client.post(
        "/api/v1/auctions",
        json={
            "title": "Seiko Chronograph",
            "description": "Vintage mechanical chronograph in good condition.",
            "category": "Watches",
            "start_price": 500_000,
            "min_increment": 25_000,
            "end_time": (datetime.now(UTC) + timedelta(days=15)).isoformat(),
        },
    )
    assert too_long.status_code == 422
    assert too_long.json()["error"]["code"] == "INVALID_DURATION"

    bad_cat = client.post(
        "/api/v1/auctions",
        json={
            "title": "Seiko Chronograph",
            "description": "Vintage mechanical chronograph in good condition.",
            "category": "Spaceships",
            "start_price": 500_000,
            "min_increment": 25_000,
            "end_time": _future(24),
        },
    )
    assert bad_cat.status_code == 422
    assert bad_cat.json()["error"]["code"] == "INVALID_CATEGORY"

    created = client.post(
        "/api/v1/auctions",
        json={
            "title": "Seiko 6139 Pogue Chronograph",
            "description": "Automatic chronograph from 1974 with original bracelet.",
            "category": "Watches",
            "start_price": 1_500_000,
            "min_increment": 50_000,
            "end_time": _future(48),
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["current_price"] == 1_500_000
    assert body["seller"]["display_name"] == "Vikram Rao"
    assert "server_time" in body


def test_list_filters_sort_and_pagination(client: TestClient) -> None:
    _register_and_login(client, "seller2@example.com", "Ananya Iyer")

    items = [
        ("Leica M3 Body", "Rangefinder film camera from 1958.", "Cameras", 8_000_000, 48),
        ("HMT Janata Watch", "Hand-wound mechanical dress watch.", "Watches", 350_000, 2),
        ("Teak Writing Desk", "Mid-century solid Burma teak desk.", "Furniture", 4_500_000, 72),
    ]
    for title, desc, cat, price, hrs in items:
        r = client.post(
            "/api/v1/auctions",
            json={
                "title": title,
                "description": desc,
                "category": cat,
                "start_price": price,
                "min_increment": 10_000,
                "end_time": _future(hrs),
            },
        )
        assert r.status_code == 201

    watches = client.get("/api/v1/auctions?category=Watches").json()
    assert watches["total"] == 1
    assert watches["items"][0]["title"] == "HMT Janata Watch"

    search = client.get("/api/v1/auctions?q=Leica").json()
    assert search["total"] == 1
    assert search["items"][0]["title"] == "Leica M3 Body"

    by_price = client.get("/api/v1/auctions?sort=price_desc").json()
    assert [i["title"] for i in by_price["items"]] == [
        "Leica M3 Body",
        "Teak Writing Desk",
        "HMT Janata Watch",
    ]

    page1 = client.get("/api/v1/auctions?sort=ending_soonest&page=1&page_size=2").json()
    assert len(page1["items"]) == 2
    assert page1["total"] == 3
    assert page1["total_pages"] == 2
    assert page1["items"][0]["title"] == "HMT Janata Watch"


def test_edit_and_delete_authorization(client: TestClient) -> None:
    _register_and_login(client, "owner@example.com", "Rohan Mehta")
    created = client.post(
        "/api/v1/auctions",
        json={
            "title": "Fender Telecaster",
            "description": "Sunburst electric guitar with maple neck.",
            "category": "Instruments",
            "start_price": 5_000_000,
            "min_increment": 100_000,
            "end_time": _future(24),
        },
    ).json()
    auction_id = created["id"]

    client.post("/api/v1/auth/logout")
    _register_and_login(client, "other@example.com", "Neha Verma")

    forbidden = client.patch(
        f"/api/v1/auctions/{auction_id}",
        json={"title": "Hijacked Title"},
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "NOT_SELLER"

    forbidden_del = client.delete(f"/api/v1/auctions/{auction_id}")
    assert forbidden_del.status_code == 403

    client.post("/api/v1/auth/logout")
    client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "strong-password-123"},
    )

    updated = client.patch(
        f"/api/v1/auctions/{auction_id}",
        json={"title": "Fender Telecaster 1998"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Fender Telecaster 1998"

    my_listings = client.get("/api/v1/auctions/me/listings").json()
    assert my_listings["total"] == 1

    deleted = client.delete(f"/api/v1/auctions/{auction_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/auctions/{auction_id}").status_code == 404
