import math
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AuthorizationError, ConflictError, NotFoundError, ValidationAppError
from app.models.auction import Auction
from app.models.bid import Bid
from app.models.user import User
from app.schemas.auction import (
    AUCTION_CATEGORIES,
    AuctionCreateRequest,
    AuctionDetailResponse,
    AuctionListItem,
    AuctionListResponse,
    AuctionStatus,
    AuctionUpdateRequest,
    BidSummary,
    MyBidAuctionItem,
    SellerSummary,
    ViewerBidState,
)
from app.storage.base import ObjectStorage


def get_db_now(db: Session) -> datetime:
    now_val = db.scalar(select(func.now()))
    if now_val is None:
        return datetime.now(UTC)
    if now_val.tzinfo is None:
        return now_val.replace(tzinfo=UTC)
    return now_val


def mask_display_name(display_name: str) -> str:
    parts = [p for p in display_name.strip().split() if p]
    if not parts:
        return "Bidder"
    if len(parts) == 1:
        return parts[0]
    return f"{parts[0]} {parts[-1][0].upper()}."


def _validate_category(category: str) -> str:
    if category not in AUCTION_CATEGORIES:
        raise ValidationAppError(
            code="INVALID_CATEGORY",
            message=f"Category must be one of: {', '.join(AUCTION_CATEGORIES)}",
        )
    return category


def _to_list_item(auction: Auction, storage: ObjectStorage) -> AuctionListItem:
    status_val: AuctionStatus = "ended" if auction.status == "ended" else "live"
    return AuctionListItem(
        id=auction.id,
        title=auction.title,
        category=auction.category,
        image_url=storage.public_url(auction.image_key) if auction.image_key else None,
        start_price=auction.start_price,
        min_increment=auction.min_increment,
        current_price=auction.current_price,
        bid_count=auction.bid_count,
        starts_at=auction.starts_at,
        end_time=auction.end_time,
        status=status_val,
        extended_count=auction.extended_count,
        created_at=auction.created_at,
    )


def create_auction(
    db: Session,
    seller: User,
    payload: AuctionCreateRequest,
    storage: ObjectStorage,
) -> AuctionDetailResponse:
    category = _validate_category(payload.category)
    db_now = get_db_now(db)
    end_time = (
        payload.end_time.replace(tzinfo=UTC)
        if payload.end_time.tzinfo is None
        else payload.end_time.astimezone(UTC)
    )
    min_end = db_now + timedelta(hours=1) - timedelta(seconds=5)
    max_end = db_now + timedelta(days=14) + timedelta(seconds=5)
    if end_time < min_end or end_time > max_end:
        raise ValidationAppError(
            code="INVALID_DURATION",
            message="Auction duration must be between 1 hour and 14 days",
        )

    auction = Auction(
        seller_id=seller.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=category,
        image_key=payload.image_key,
        start_price=payload.start_price,
        min_increment=payload.min_increment,
        current_price=payload.start_price,
        bid_count=0,
        starts_at=db_now,
        end_time=end_time,
        status="live",
        extended_count=0,
    )
    db.add(auction)
    db.commit()
    db.refresh(auction)
    return get_auction_detail(db, auction.id, seller, storage)


def update_auction(
    db: Session,
    auction_id: uuid.UUID,
    user: User,
    payload: AuctionUpdateRequest,
    storage: ObjectStorage,
) -> AuctionDetailResponse:
    auction = db.scalar(select(Auction).where(Auction.id == auction_id))
    if auction is None:
        raise NotFoundError(code="AUCTION_NOT_FOUND", message="Auction not found")
    if auction.seller_id != user.id:
        raise AuthorizationError(code="NOT_SELLER", message="Only the seller can edit this listing")
    if auction.status != "live" or auction.bid_count > 0:
        raise ConflictError(
            code="AUCTION_LOCKED",
            message="Listings cannot be edited after receiving a bid or ending",
        )

    if payload.title is not None:
        auction.title = payload.title.strip()
    if payload.description is not None:
        auction.description = payload.description.strip()
    if payload.category is not None:
        auction.category = _validate_category(payload.category)
    if payload.image_key is not None:
        auction.image_key = payload.image_key
    if payload.start_price is not None:
        auction.start_price = payload.start_price
        auction.current_price = payload.start_price
    if payload.min_increment is not None:
        auction.min_increment = payload.min_increment

    db.commit()
    return get_auction_detail(db, auction.id, user, storage)


def delete_auction(db: Session, auction_id: uuid.UUID, user: User) -> None:
    auction = db.scalar(select(Auction).where(Auction.id == auction_id))
    if auction is None:
        raise NotFoundError(code="AUCTION_NOT_FOUND", message="Auction not found")
    if auction.seller_id != user.id:
        raise AuthorizationError(
            code="NOT_SELLER", message="Only the seller can cancel this listing"
        )
    if auction.status != "live" or auction.bid_count > 0:
        raise ConflictError(
            code="AUCTION_LOCKED",
            message="Listings cannot be cancelled after receiving a bid or ending",
        )
    db.delete(auction)
    db.commit()


def list_auctions(
    db: Session,
    storage: ObjectStorage,
    status_filter: str = "live",
    category: str | None = None,
    query: str | None = None,
    ending_soon: bool = False,
    sort: str = "ending_soonest",
    page: int = 1,
    page_size: int = 12,
) -> AuctionListResponse:
    db_now = get_db_now(db)
    stmt = select(Auction)

    if status_filter in {"live", "ended"}:
        stmt = stmt.where(Auction.status == status_filter)
    if category:
        stmt = stmt.where(Auction.category == category)
    if query and query.strip():
        pattern = f"%{query.strip()}%"
        stmt = stmt.where(or_(Auction.title.ilike(pattern), Auction.description.ilike(pattern)))
    if ending_soon:
        stmt = stmt.where(
            Auction.status == "live",
            Auction.end_time > db_now,
            Auction.end_time <= db_now + timedelta(hours=1),
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    if sort == "newest":
        stmt = stmt.order_by(desc(Auction.created_at))
    elif sort in {"price", "price_asc"}:
        stmt = stmt.order_by(asc(Auction.current_price), asc(Auction.end_time))
    elif sort == "price_desc":
        stmt = stmt.order_by(desc(Auction.current_price), asc(Auction.end_time))
    else:
        stmt = stmt.order_by(asc(Auction.end_time), desc(Auction.created_at))

    offset = (page - 1) * page_size
    rows = db.scalars(stmt.offset(offset).limit(page_size)).all()
    total_pages = max(1, math.ceil(total / page_size))

    return AuctionListResponse(
        items=[_to_list_item(a, storage) for a in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        server_time=db_now,
    )


def _compute_viewer_state(
    db: Session,
    auction: Auction,
    viewer: User | None,
    highest_bidder_id: uuid.UUID | None,
) -> ViewerBidState:
    if viewer is None:
        return "none"
    if auction.status == "ended":
        if auction.winner_id == viewer.id:
            return "won"
        has_bid = db.scalar(
            select(Bid.id).where(Bid.auction_id == auction.id, Bid.bidder_id == viewer.id).limit(1)
        )
        return "lost" if has_bid is not None else "none"
    if highest_bidder_id == viewer.id:
        return "winning"
    has_bid = db.scalar(
        select(Bid.id).where(Bid.auction_id == auction.id, Bid.bidder_id == viewer.id).limit(1)
    )
    return "outbid" if has_bid is not None else "none"


def get_auction_detail(
    db: Session,
    auction_id: uuid.UUID,
    viewer: User | None,
    storage: ObjectStorage,
) -> AuctionDetailResponse:
    from app.services.bid_service import close_auction_if_due

    close_auction_if_due(db, auction_id)
    db_now = get_db_now(db)
    auction = db.scalar(
        select(Auction)
        .options(joinedload(Auction.seller), joinedload(Auction.winner))
        .where(Auction.id == auction_id)
    )
    if auction is None:
        raise NotFoundError(code="AUCTION_NOT_FOUND", message="Auction not found")

    recent_bids = db.scalars(
        select(Bid)
        .options(joinedload(Bid.bidder))
        .where(Bid.auction_id == auction.id)
        .order_by(desc(Bid.amount))
        .limit(20)
    ).all()

    highest_bidder_id = recent_bids[0].bidder_id if recent_bids else None
    viewer_state = _compute_viewer_state(db, auction, viewer, highest_bidder_id)

    bid_summaries = [
        BidSummary(
            id=b.id,
            bidder_name=mask_display_name(b.bidder.display_name),
            amount=b.amount,
            created_at=b.created_at,
            is_mine=viewer is not None and b.bidder_id == viewer.id,
        )
        for b in recent_bids
    ]

    status_val: AuctionStatus = "ended" if auction.status == "ended" else "live"
    winner_name = (
        mask_display_name(auction.winner.display_name) if auction.winner is not None else None
    )

    return AuctionDetailResponse(
        id=auction.id,
        title=auction.title,
        description=auction.description,
        category=auction.category,
        image_key=auction.image_key,
        image_url=storage.public_url(auction.image_key) if auction.image_key else None,
        start_price=auction.start_price,
        min_increment=auction.min_increment,
        current_price=auction.current_price,
        bid_count=auction.bid_count,
        starts_at=auction.starts_at,
        end_time=auction.end_time,
        status=status_val,
        extended_count=auction.extended_count,
        winner_name=winner_name,
        winning_amount=auction.winning_amount,
        created_at=auction.created_at,
        server_time=db_now,
        seller=SellerSummary.model_validate(auction.seller),
        bids=bid_summaries,
        viewer_state=viewer_state,
    )


def list_my_listings(
    db: Session,
    seller: User,
    storage: ObjectStorage,
    page: int = 1,
    page_size: int = 20,
) -> AuctionListResponse:
    db_now = get_db_now(db)
    stmt = select(Auction).where(Auction.seller_id == seller.id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(desc(Auction.created_at)).offset((page - 1) * page_size).limit(page_size)
    ).all()
    total_pages = max(1, math.ceil(total / page_size))
    return AuctionListResponse(
        items=[_to_list_item(a, storage) for a in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        server_time=db_now,
    )


def list_my_bids(
    db: Session,
    user: User,
    storage: ObjectStorage,
) -> list[MyBidAuctionItem]:
    db_now = get_db_now(db)
    my_max_subq = (
        select(
            Bid.auction_id.label("auction_id"),
            func.max(Bid.amount).label("my_highest_bid"),
        )
        .where(Bid.bidder_id == user.id)
        .group_by(Bid.auction_id)
        .subquery()
    )
    rows = db.execute(
        select(Auction, my_max_subq.c.my_highest_bid)
        .join(my_max_subq, Auction.id == my_max_subq.c.auction_id)
        .order_by(asc(Auction.status), desc(Auction.end_time))
    ).all()

    items: list[MyBidAuctionItem] = []
    for row in rows:
        auction: Auction = row[0]
        my_highest = int(row[1])
        status_val: AuctionStatus = "ended" if auction.status == "ended" else "live"
        state: Literal["winning", "outbid", "won", "lost"]
        if status_val == "ended":
            state = "won" if auction.winner_id == user.id else "lost"
        else:
            state = "winning" if my_highest == auction.current_price else "outbid"
        items.append(
            MyBidAuctionItem(
                auction_id=auction.id,
                title=auction.title,
                category=auction.category,
                image_url=storage.public_url(auction.image_key) if auction.image_key else None,
                current_price=auction.current_price,
                my_highest_bid=my_highest,
                bid_count=auction.bid_count,
                end_time=auction.end_time,
                status=status_val,
                state=state,
                server_time=db_now,
            )
        )
    return items
