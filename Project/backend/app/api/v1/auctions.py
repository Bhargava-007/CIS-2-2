import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.db import get_db
from app.models.user import User
from app.schemas.auction import (
    AuctionCreateRequest,
    AuctionDetailResponse,
    AuctionListResponse,
    AuctionUpdateRequest,
    MyBidAuctionItem,
)
from app.services import auction_service
from app.storage import get_storage
from app.storage.base import ObjectStorage

router = APIRouter(prefix="/auctions", tags=["auctions"])


@router.get("", response_model=AuctionListResponse)
def list_auctions(
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
    status_filter: Annotated[str, Query(alias="status")] = "live",
    category: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    ending_soon: Annotated[bool, Query()] = False,
    sort: Annotated[str, Query()] = "ending_soonest",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 12,
) -> AuctionListResponse:
    return auction_service.list_auctions(
        db=db,
        storage=storage,
        status_filter=status_filter,
        category=category,
        query=q,
        ending_soon=ending_soon,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=AuctionDetailResponse, status_code=status.HTTP_201_CREATED)
def create_auction(
    payload: AuctionCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
) -> AuctionDetailResponse:
    return auction_service.create_auction(db, current_user, payload, storage)


@router.get("/me/listings", response_model=AuctionListResponse)
def my_listings(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> AuctionListResponse:
    return auction_service.list_my_listings(
        db, current_user, storage, page=page, page_size=page_size
    )


@router.get("/me/bids", response_model=list[MyBidAuctionItem])
def my_bids(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
) -> list[MyBidAuctionItem]:
    return auction_service.list_my_bids(db, current_user, storage)


@router.get("/{auction_id}", response_model=AuctionDetailResponse)
def get_auction(
    auction_id: uuid.UUID,
    viewer: Annotated[User | None, Depends(get_optional_user)],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
) -> AuctionDetailResponse:
    return auction_service.get_auction_detail(db, auction_id, viewer, storage)


@router.patch("/{auction_id}", response_model=AuctionDetailResponse)
def update_auction(
    auction_id: uuid.UUID,
    payload: AuctionUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
) -> AuctionDetailResponse:
    return auction_service.update_auction(db, auction_id, current_user, payload, storage)


@router.delete("/{auction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_auction(
    auction_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    auction_service.delete_auction(db, auction_id, current_user)
