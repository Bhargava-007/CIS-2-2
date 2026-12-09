import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.db import get_db
from app.models.user import User
from app.schemas.bid import AuctionStateResponse, PlaceBidRequest, PlaceBidResponse
from app.services import bid_service

router = APIRouter(prefix="/auctions", tags=["bids"])


@router.post(
    "/{auction_id}/bids",
    response_model=PlaceBidResponse,
    status_code=status.HTTP_201_CREATED,
)
def place_bid(
    auction_id: uuid.UUID,
    payload: PlaceBidRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> PlaceBidResponse:
    return bid_service.place_bid(db, auction_id, current_user, payload.amount)


@router.get("/{auction_id}/state", response_model=AuctionStateResponse)
def get_auction_state(
    auction_id: uuid.UUID,
    viewer: Annotated[User | None, Depends(get_optional_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AuctionStateResponse:
    return bid_service.get_auction_state(db, auction_id, viewer)
