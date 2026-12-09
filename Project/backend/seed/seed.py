"""Idempotent seed script populating realistic users, auctions, bids, and images.

Run via:
    make seed
"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from typing import TypedDict

from app.core.db import get_session_factory
from app.core.security import hash_password
from app.models.auction import Auction
from app.models.bid import Bid
from app.models.user import User
from app.storage import get_storage
from app.storage.base import ObjectStorage
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import func, select
from sqlalchemy.orm import Session

SEED_PASSWORD = "gavel-demo-password-123"
SEED_IMAGES_DIR = Path(__file__).resolve().parent / "images"

CATEGORY_TONES: dict[str, tuple[int, int, int]] = {
    "Watches": (229, 224, 212),
    "Cameras": (223, 220, 214),
    "Furniture": (226, 218, 204),
    "Books": (233, 228, 217),
    "Ceramics": (228, 223, 213),
    "Instruments": (222, 215, 203),
    "Art": (232, 227, 216),
    "Other": (230, 226, 216),
}


class SeedAuctionSpec(TypedDict):
    title: str
    description: str
    category: str
    seller_idx: int
    start_price: int
    min_increment: int
    state: str  # "live" | "ending_soon" | "ended_sold" | "ended_unsold"
    bid_steps: int
    hours_offset: float


SEED_USERS: list[tuple[str, str]] = [
    ("aarav@gavel.local", "Aarav Kulkarni"),
    ("meera@gavel.local", "Meera Nair"),
    ("rohan@gavel.local", "Rohan Deshmukh"),
    ("ananya@gavel.local", "Ananya Iyer"),
    ("vikram@gavel.local", "Vikramaditya Rao"),
    ("kavya@gavel.local", "Kavya Menon"),
    ("siddharth@gavel.local", "Siddharth Joshi"),
    ("priya@gavel.local", "Priya Chatterjee"),
]

SEED_AUCTIONS: list[SeedAuctionSpec] = [
    {
        "title": "HMT Janata Hand-Wound Dress Watch, c. 1978",
        "description": (
            "Original silver sunburst dial with applied baton indices and blued seconds hand. "
            "35mm stainless steel case housing the 17-jewel Citizen-licensed 0231 calibre. "
            "Recently serviced; keeps steady time within 20 seconds per day."
        ),
        "category": "Watches",
        "seller_idx": 0,
        "start_price": 450_000,
        "min_increment": 25_000,
        "state": "ending_soon",
        "bid_steps": 5,
        "hours_offset": 0.45,
    },
    {
        "title": "Seiko 6139-6002 Automatic Chronograph (Yellow Dial)",
        "description": (
            "1974 Seiko chronograph with inner rotating bezel and original H-link bracelet. "
            "Chronograph resets crisply to zero; unpolished case edges with honest wear."
        ),
        "category": "Watches",
        "seller_idx": 1,
        "start_price": 2_400_000,
        "min_increment": 100_000,
        "state": "live",
        "bid_steps": 4,
        "hours_offset": 18.0,
    },
    {
        "title": "Omega Seamaster De Ville 18k Gold-Capped, 1966",
        "description": (
            "Monocoque gold-capped case with crosshair cream dial and calibre 562 automatic "
            "movement. Supplied on a dark brown calfskin strap with archive extract."
        ),
        "category": "Watches",
        "seller_idx": 2,
        "start_price": 5_500_000,
        "min_increment": 200_000,
        "state": "live",
        "bid_steps": 6,
        "hours_offset": 42.0,
    },
    {
        "title": "Favre-Leuba Sea Chief Manual Wind",
        "description": (
            "Cleanly preserved 1960s Bombay-market Sea Chief with twin-barrel manual movement "
            "and original signed crown."
        ),
        "category": "Watches",
        "seller_idx": 3,
        "start_price": 600_000,
        "min_increment": 30_000,
        "state": "ended_sold",
        "bid_steps": 4,
        "hours_offset": -4.0,
    },
    {
        "title": "Leica M3 Single-Stroke Rangefinder Body, 1959",
        "description": (
            "Chrome body #964xxx with bright 0.91x viewfinder and accurate framelines. "
            "Shutter curtains are light-tight; slow speeds tuned by a specialist in 2025."
        ),
        "category": "Cameras",
        "seller_idx": 4,
        "start_price": 9_500_000,
        "min_increment": 250_000,
        "state": "live",
        "bid_steps": 5,
        "hours_offset": 28.0,
    },
    {
        "title": "Nikon FM2n Chrome with Nikkor 50mm f/1.4 AI-S",
        "description": (
            "All-mechanical 35mm SLR featuring titanium honeycomb shutter up to 1/4000s. "
            "Meter responds accurately; lens optics free of haze or fungus."
        ),
        "category": "Cameras",
        "seller_idx": 5,
        "start_price": 2_800_000,
        "min_increment": 100_000,
        "state": "ending_soon",
        "bid_steps": 6,
        "hours_offset": 0.65,
    },
    {
        "title": "Hasselblad 500C/M with Carl Zeiss Planar 80mm f/2.8",
        "description": (
            "Medium-format 6x6 kit including A12 film back and waist-level finder. "
            "Leaf shutter fires cleanly at all speeds from 1s to 1/500s."
        ),
        "category": "Cameras",
        "seller_idx": 6,
        "start_price": 11_000_000,
        "min_increment": 500_000,
        "state": "live",
        "bid_steps": 3,
        "hours_offset": 72.0,
    },
    {
        "title": "Rolleiflex 3.5F Twin-Lens Reflex (Planar)",
        "description": (
            "German twin-lens reflex with coupled selenium meter and Maxwell bright screen. "
            "Includes original leather ever-ready case and lens cap."
        ),
        "category": "Cameras",
        "seller_idx": 7,
        "start_price": 8_500_000,
        "min_increment": 250_000,
        "state": "ended_sold",
        "bid_steps": 5,
        "hours_offset": -12.0,
    },
    {
        "title": "Mid-Century Burma Teak Architect's Writing Desk",
        "description": (
            "1960s solid Burma teak writing table with three dovetailed drawers and brass "
            "pulls. Hand-rubbed shellac finish; dimensions 135cm x 70cm x 76cm."
        ),
        "category": "Furniture",
        "seller_idx": 0,
        "start_price": 4_200_000,
        "min_increment": 150_000,
        "state": "live",
        "bid_steps": 4,
        "hours_offset": 64.0,
    },
    {
        "title": "Pair of Cane-Back Teak Reading Chairs, Chandigarh Style",
        "description": (
            "Matched pair of low-slung lounge chairs in seasoned teak with freshly woven "
            "natural rattan cane seats and backrests."
        ),
        "category": "Furniture",
        "seller_idx": 1,
        "start_price": 3_600_000,
        "min_increment": 150_000,
        "state": "live",
        "bid_steps": 2,
        "hours_offset": 96.0,
    },
    {
        "title": "Rosewood Campaign Sideboard with Brass Corners",
        "description": (
            "Compact colonial-era rosewood chest with recessed brass hardware and two "
            "adjustable interior shelves."
        ),
        "category": "Furniture",
        "seller_idx": 2,
        "start_price": 5_000_000,
        "min_increment": 200_000,
        "state": "ended_unsold",
        "bid_steps": 0,
        "hours_offset": -8.0,
    },
    {
        "title": "1954 First Indian Edition: The Discovery of India",
        "description": (
            "Hardcover Meridian Books / Signet Press edition in original unclipped dust "
            "jacket. Tight binding, clean endpapers, minor shelf wear at spine head."
        ),
        "category": "Books",
        "seller_idx": 3,
        "start_price": 750_000,
        "min_increment": 50_000,
        "state": "live",
        "bid_steps": 3,
        "hours_offset": 36.0,
    },
    {
        "title": "Complete 4-Volume Flora of British India (1875 Reprint)",
        "description": (
            "Half-calf leather binding with marbled boards by J.D. Hooker. "
            "All botanical plates intact without foxing."
        ),
        "category": "Books",
        "seller_idx": 4,
        "start_price": 1_800_000,
        "min_increment": 75_000,
        "state": "ending_soon",
        "bid_steps": 4,
        "hours_offset": 0.8,
    },
    {
        "title": "Signed Monograph: Architecture of Laurie Baker",
        "description": (
            "Out-of-print architectural study with measured drawings and photographs, "
            "signed by the author on the half-title page."
        ),
        "category": "Books",
        "seller_idx": 5,
        "start_price": 400_000,
        "min_increment": 25_000,
        "state": "ended_sold",
        "bid_steps": 3,
        "hours_offset": -24.0,
    },
    {
        "title": "Pondicherry Wood-Fired Stoneware Tea Bowl",
        "description": (
            "Wheel-thrown stoneware chawan with natural ash glaze from a 72-hour wood kiln "
            "firing. Diameter 12.5cm; signed by potter on foot ring."
        ),
        "category": "Ceramics",
        "seller_idx": 6,
        "start_price": 320_000,
        "min_increment": 20_000,
        "state": "live",
        "bid_steps": 5,
        "hours_offset": 14.0,
    },
    {
        "title": "Jaipur Blue Pottery Fluted Amphora Vase",
        "description": (
            "Hand-painted quartz-paste ceramic vase featuring cobalt floral motifs over a "
            "warm ivory ground. Height 28cm."
        ),
        "category": "Ceramics",
        "seller_idx": 7,
        "start_price": 480_000,
        "min_increment": 25_000,
        "state": "live",
        "bid_steps": 2,
        "hours_offset": 50.0,
    },
    {
        "title": "Celadon-Glazed Porcelain Pouring Vessel",
        "description": (
            "Minimalist studio porcelain pitcher with fine crackle celadon glaze and crisp "
            "spout geometry."
        ),
        "category": "Ceramics",
        "seller_idx": 0,
        "start_price": 290_000,
        "min_increment": 20_000,
        "state": "ended_unsold",
        "bid_steps": 0,
        "hours_offset": -30.0,
    },
    {
        "title": "Fender Telecaster American Standard, 1998 (Butterscotch)",
        "description": (
            "Ash body with maple neck, medium jumbo frets, and original hard-shell case. "
            "Low action, zero fret buzz, unmodified electronics."
        ),
        "category": "Instruments",
        "seller_idx": 1,
        "start_price": 7_200_000,
        "min_increment": 200_000,
        "state": "live",
        "bid_steps": 4,
        "hours_offset": 22.0,
    },
    {
        "title": "Concert-Grade Miraj Sitar in Seasoned Tun Wood",
        "description": (
            "Seven-main-string Vilayat Khan style sitar with hand-carved bone bridges and "
            "fibreglass flight case. Rich sustain across all octaves."
        ),
        "category": "Instruments",
        "seller_idx": 2,
        "start_price": 3_400_000,
        "min_increment": 100_000,
        "state": "ending_soon",
        "bid_steps": 5,
        "hours_offset": 0.3,
    },
    {
        "title": "Roland Juno-106 Analog Polyphonic Synthesizer",
        "description": (
            "Fully recapped voice chips with calibrated chorus and crisp slider action. "
            "230V Indian mains transformer fitted internally."
        ),
        "category": "Instruments",
        "seller_idx": 3,
        "start_price": 12_000_000,
        "min_increment": 500_000,
        "state": "ended_sold",
        "bid_steps": 6,
        "hours_offset": -18.0,
    },
    {
        "title": "Framed Woodblock Print: Monsoon over Malabar",
        "description": (
            "Limited edition 14/30 hand-pulled woodblock print on Japanese kozo paper, "
            "museum-mounted in solid white oak frame."
        ),
        "category": "Art",
        "seller_idx": 4,
        "start_price": 900_000,
        "min_increment": 50_000,
        "state": "live",
        "bid_steps": 3,
        "hours_offset": 84.0,
    },
    {
        "title": "Charcoal Study on Arches Rag Paper, 1989",
        "description": (
            "Architectural courtyard study in compressed charcoal, 42cm x 56cm, provenance "
            "from a private Mumbai collection."
        ),
        "category": "Art",
        "seller_idx": 5,
        "start_price": 1_500_000,
        "min_increment": 75_000,
        "state": "ended_sold",
        "bid_steps": 3,
        "hours_offset": -48.0,
    },
    {
        "title": "Braun SK-45 Desk Fan by Dieter Rams, 1963",
        "description": (
            "Iconic cylinder desk fan in matte off-white ABS housing. Quiet motor runs on "
            "220-240V AC with original two-speed rocker switch."
        ),
        "category": "Other",
        "seller_idx": 6,
        "start_price": 1_600_000,
        "min_increment": 75_000,
        "state": "live",
        "bid_steps": 2,
        "hours_offset": 120.0,
    },
    {
        "title": "Olivetti Lettera 32 Portable Typewriter, 1968",
        "description": (
            "Mint-blue aluminium body designed by Marcello Nizzoli. Fresh black/red ribbon "
            "installed; platen rubber supple."
        ),
        "category": "Other",
        "seller_idx": 7,
        "start_price": 850_000,
        "min_increment": 40_000,
        "state": "ended_unsold",
        "bid_steps": 0,
        "hours_offset": -6.0,
    },
]


def _generate_placeholder_image(category: str, index: int) -> bytes:
    """Create a calm, textured flat-tone catalogue placeholder with Pillow."""
    base_rgb = CATEGORY_TONES.get(category, (230, 226, 216))
    width, height = 800, 600
    img = Image.new("RGB", (width, height), color=base_rgb)
    draw = ImageDraw.Draw(img)

    rng = random.Random(index + 100)
    for _ in range(1800):
        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)
        delta = rng.randint(-5, 5)
        dot_color = (
            max(0, min(255, base_rgb[0] + delta)),
            max(0, min(255, base_rgb[1] + delta)),
            max(0, min(255, base_rgb[2] + delta)),
        )
        draw.point((x, y), fill=dot_color)

    # Subtle inner hairline border
    border_color = (base_rgb[0] - 18, base_rgb[1] - 18, base_rgb[2] - 18)
    draw.rectangle([28, 28, width - 29, height - 29], outline=border_color, width=1)

    font = ImageFont.load_default()
    label = f"{category}  |  Lot {index + 1:02d}"
    text_color = (91, 95, 88)
    draw.text((48, height - 64), label, fill=text_color, font=font)

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _resolve_image_key(storage: ObjectStorage, category: str, index: int) -> str:
    if SEED_IMAGES_DIR.exists():
        for ext in ("jpg", "jpeg", "png", "webp"):
            candidate = SEED_IMAGES_DIR / f"lot_{index + 1:02d}.{ext}"
            if candidate.exists():
                key = f"seed/lot_{index + 1:02d}.{ext}"
                storage.save_bytes(key, candidate.read_bytes())
                return key

    key = f"seed/lot_{index + 1:02d}.png"
    storage.save_bytes(key, _generate_placeholder_image(category, index))
    return key


def seed_database(db: Session, storage: ObjectStorage) -> tuple[int, int]:
    """Insert seed users and auctions idempotently. Returns (users_created, auctions_created)."""
    db_now_val = db.scalar(select(func.now()))
    db_now = (
        db_now_val.replace(tzinfo=UTC)
        if db_now_val is not None and db_now_val.tzinfo is None
        else (db_now_val or datetime.now(UTC))
    )

    users: list[User] = []
    users_created = 0
    for email, display_name in SEED_USERS:
        existing = db.scalar(select(User).where(User.email == email))
        if existing is not None:
            users.append(existing)
            continue
        user = User(
            email=email,
            display_name=display_name,
            password_hash=hash_password(SEED_PASSWORD),
        )
        db.add(user)
        db.flush()
        users.append(user)
        users_created += 1

    auctions_created = 0
    for idx, spec in enumerate(SEED_AUCTIONS):
        existing_auc = db.scalar(select(Auction).where(Auction.title == spec["title"]))
        if existing_auc is not None:
            continue

        seller = users[spec["seller_idx"]]
        image_key = _resolve_image_key(storage, spec["category"], idx)
        end_time = db_now + timedelta(hours=spec["hours_offset"])
        starts_at = min(db_now - timedelta(days=2), end_time - timedelta(days=2))
        is_ended = spec["state"].startswith("ended")

        auction = Auction(
            seller_id=seller.id,
            title=spec["title"],
            description=spec["description"],
            category=spec["category"],
            image_key=image_key,
            start_price=spec["start_price"],
            min_increment=spec["min_increment"],
            current_price=spec["start_price"],
            bid_count=0,
            starts_at=starts_at,
            end_time=end_time,
            status="ended" if is_ended else "live",
            extended_count=0,
        )
        db.add(auction)
        db.flush()

        bidder_pool = [u for i, u in enumerate(users) if i != spec["seller_idx"]]
        last_amount = spec["start_price"]
        last_bidder: User | None = None

        for step in range(spec["bid_steps"]):
            bidder = bidder_pool[(idx + step) % len(bidder_pool)]
            amount = spec["start_price"] if step == 0 else last_amount + spec["min_increment"]
            bid_time = starts_at + timedelta(hours=step + 1)
            if bid_time >= end_time:
                bid_time = end_time - timedelta(minutes=10 * (spec["bid_steps"] - step))
            db.add(
                Bid(
                    auction_id=auction.id,
                    bidder_id=bidder.id,
                    amount=amount,
                    created_at=bid_time,
                )
            )
            last_amount = amount
            last_bidder = bidder

        if spec["bid_steps"] > 0 and last_bidder is not None:
            auction.current_price = last_amount
            auction.bid_count = spec["bid_steps"]
            auction.winner_id = last_bidder.id
            if is_ended:
                auction.winning_amount = last_amount

        auctions_created += 1

    db.commit()
    return users_created, auctions_created


def main() -> None:
    storage = get_storage()
    with get_session_factory()() as db:
        users_created, auctions_created = seed_database(db, storage)
    print(f"Seed complete: {users_created} user(s) created, {auctions_created} auction(s) created.")


if __name__ == "__main__":
    main()
