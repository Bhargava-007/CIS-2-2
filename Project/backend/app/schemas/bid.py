import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.auction import AuctionStatus


class PlaceBidRequest(BaseModel):
    amount: int = Field(gt=0)


class PlaceBidResponse(BaseModel):
    bid_id: uuid.UUID
    auction_id: uuid.UUID
    amount: int
    current_price: int
    bid_count: int
    end_time: datetime
    extended_count: int
    extended: bool
    server_time: datetime


class AuctionStateResponse(BaseModel):
    id: uuid.UUID
    current_price: int
    bid_count: int
    end_time: datetime
    status: AuctionStatus
    extended_count: int
    server_time: datetime
    is_leading: bool
