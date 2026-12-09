import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AuthorizationError, ConflictError, NotFoundError, ValidationAppError
from app.models.auction import Auction
from app.models.bid import Bid
from app.models.user import User
from app.schemas.auction import AuctionStatus
from app.schemas.bid import AuctionStateResponse, PlaceBidResponse


def _db_now(db: Session) -> datetime:
    now_val = db.scalar(select(func.now()))
    if now_val is None:
        return datetime.now(UTC)
    if now_val.tzinfo is None:
        return now_val.replace(tzinfo=UTC)
    return now_val


def _finalize_auction_locked(db: Session, auction: Auction) -> bool:
    """Idempotently transition a locked auction row to ended. Returns True if it changed."""
    if auction.status == "ended":
        return False

    top_bid = db.scalar(
        select(Bid).where(Bid.auction_id == auction.id).order_by(desc(Bid.amount)).limit(1)
    )
    auction.status = "ended"
    if top_bid is not None:
        auction.winner_id = top_bid.bidder_id
        auction.winning_amount = top_bid.amount
        auction.current_price = top_bid.amount
    else:
        auction.winner_id = None
        auction.winning_amount = None
    return True


def close_auction_if_due(db: Session, auction_id: uuid.UUID) -> None:
    """Lazy-close a single auction if its DB end_time has passed."""
    db_now = _db_now(db)
    auction = db.scalar(select(Auction).where(Auction.id == auction_id))
    if auction is None or auction.status == "ended" or auction.end_time > db_now:
        return

    locked = db.scalar(select(Auction).where(Auction.id == auction_id).with_for_update())
    if locked is None:
        return
    db_now = _db_now(db)
    if locked.status == "live" and locked.end_time <= db_now:
        _finalize_auction_locked(db, locked)
        db.commit()


def place_bid(
    db: Session,
    auction_id: uuid.UUID,
    bidder: User,
    amount: int,
) -> PlaceBidResponse:
    """Place a bid atomically inside a single database transaction."""
    settings = get_settings()

    auction = db.scalar(select(Auction).where(Auction.id == auction_id).with_for_update())
    if auction is None:
        raise NotFoundError(code="AUCTION_NOT_FOUND", message="Auction not found")

    db_now = _db_now(db)
    if auction.status == "ended":
        raise ConflictError(code="AUCTION_ENDED", message="This auction has already ended")

    if auction.end_time <= db_now:
        _finalize_auction_locked(db, auction)
        db.commit()
        raise ConflictError(code="AUCTION_ENDED", message="This auction has already ended")

    if auction.seller_id == bidder.id:
        raise AuthorizationError(
            code="SELLER_CANNOT_BID",
            message="Sellers cannot bid on their own listings",
        )

    if auction.bid_count > 0 and auction.winner_id == bidder.id:
        raise ConflictError(
            code="ALREADY_HIGHEST_BIDDER",
            message="You are already the highest bidder",
        )

    min_required = (
        auction.start_price
        if auction.bid_count == 0
        else auction.current_price + auction.min_increment
    )
    if amount < min_required:
        raise ValidationAppError(
            code="BID_TOO_LOW",
            message="Bid amount is below the minimum required bid",
            details={"minimum_bid": min_required},
        )

    bid = Bid(
        auction_id=auction.id,
        bidder_id=bidder.id,
        amount=amount,
    )
    db.add(bid)

    auction.current_price = amount
    auction.bid_count += 1
    auction.winner_id = bidder.id

    extended = False
    window = timedelta(seconds=settings.anti_snipe_window_seconds)
    if (auction.end_time - db_now) <= window:
        auction.end_time = auction.end_time + timedelta(
            seconds=settings.anti_snipe_extension_seconds
        )
        auction.extended_count += 1
        extended = True

    db.commit()
    db.refresh(bid)
    db.refresh(auction)

    return PlaceBidResponse(
        bid_id=bid.id,
        auction_id=auction.id,
        amount=bid.amount,
        current_price=auction.current_price,
        bid_count=auction.bid_count,
        end_time=auction.end_time,
        extended_count=auction.extended_count,
        extended=extended,
        server_time=db_now,
    )


def get_auction_state(
    db: Session,
    auction_id: uuid.UUID,
    viewer: User | None,
) -> AuctionStateResponse:
    """Return lightweight auction state for 2-second polling."""
    close_auction_if_due(db, auction_id)
    db_now = _db_now(db)
    auction = db.scalar(select(Auction).where(Auction.id == auction_id))
    if auction is None:
        raise NotFoundError(code="AUCTION_NOT_FOUND", message="Auction not found")

    status_val: AuctionStatus = "ended" if auction.status == "ended" else "live"
    is_leading = viewer is not None and auction.bid_count > 0 and auction.winner_id == viewer.id
    return AuctionStateResponse(
        id=auction.id,
        current_price=auction.current_price,
        bid_count=auction.bid_count,
        end_time=auction.end_time,
        status=status_val,
        extended_count=auction.extended_count,
        server_time=db_now,
        is_leading=is_leading,
    )
