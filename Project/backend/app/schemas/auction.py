import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AUCTION_CATEGORIES: tuple[str, ...] = (
    "Watches",
    "Cameras",
    "Furniture",
    "Books",
    "Ceramics",
    "Instruments",
    "Art",
    "Other",
)

AuctionStatus = Literal["live", "ended"]
ViewerBidState = Literal["winning", "outbid", "won", "lost", "none"]


class SellerSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str


class BidSummary(BaseModel):
    id: uuid.UUID
    bidder_name: str
    amount: int
    created_at: datetime
    is_mine: bool = False


class AuctionCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=5000)
    category: str = Field(min_length=2, max_length=64)
    image_key: str | None = Field(default=None, max_length=255)
    start_price: int = Field(gt=0)
    min_increment: int = Field(gt=0)
    end_time: datetime


class AuctionUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    category: str | None = Field(default=None, min_length=2, max_length=64)
    image_key: str | None = Field(default=None, max_length=255)
    start_price: int | None = Field(default=None, gt=0)
    min_increment: int | None = Field(default=None, gt=0)


class AuctionListItem(BaseModel):
    id: uuid.UUID
    title: str
    category: str
    image_url: str | None
    start_price: int
    min_increment: int
    current_price: int
    bid_count: int
    starts_at: datetime
    end_time: datetime
    status: AuctionStatus
    extended_count: int
    created_at: datetime


class AuctionListResponse(BaseModel):
    items: list[AuctionListItem]
    total: int
    page: int
    page_size: int
    total_pages: int
    server_time: datetime


class AuctionDetailResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str
    category: str
    image_key: str | None
    image_url: str | None
    start_price: int
    min_increment: int
    current_price: int
    bid_count: int
    starts_at: datetime
    end_time: datetime
    status: AuctionStatus
    extended_count: int
    winner_name: str | None
    winning_amount: int | None
    created_at: datetime
    server_time: datetime
    seller: SellerSummary
    bids: list[BidSummary]
    viewer_state: ViewerBidState


class MyBidAuctionItem(BaseModel):
    auction_id: uuid.UUID
    title: str
    category: str
    image_url: str | None
    current_price: int
    my_highest_bid: int
    bid_count: int
    end_time: datetime
    status: AuctionStatus
    state: Literal["winning", "outbid", "won", "lost"]
    server_time: datetime
