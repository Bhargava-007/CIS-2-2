export type AuctionStatus = "live" | "ended";
export type ViewerBidState = "winning" | "outbid" | "won" | "lost" | "none";

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown> | unknown[] | null;
  };
}

export interface User {
  id: string;
  email: string;
  display_name: string;
  created_at: string;
}

export interface SellerSummary {
  id: string;
  display_name: string;
}

export interface BidSummary {
  id: string;
  bidder_name: string;
  amount: number;
  created_at: string;
  is_mine: boolean;
}

export interface AuctionListItem {
  id: string;
  title: string;
  category: string;
  image_url: string | null;
  start_price: number;
  min_increment: number;
  current_price: number;
  bid_count: number;
  starts_at: string;
  end_time: string;
  status: AuctionStatus;
  extended_count: number;
  created_at: string;
}

export interface AuctionListResponse {
  items: AuctionListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  server_time: string;
}

export interface AuctionDetail {
  id: string;
  title: string;
  description: string;
  category: string;
  image_key: string | null;
  image_url: string | null;
  start_price: number;
  min_increment: number;
  current_price: number;
  bid_count: number;
  starts_at: string;
  end_time: string;
  status: AuctionStatus;
  extended_count: number;
  winner_name: string | null;
  winning_amount: number | null;
  created_at: string;
  server_time: string;
  seller: SellerSummary;
  bids: BidSummary[];
  viewer_state: ViewerBidState;
}

export interface AuctionState {
  id: string;
  current_price: number;
  bid_count: number;
  end_time: string;
  status: AuctionStatus;
  extended_count: number;
  server_time: string;
  is_leading: boolean;
}

export interface PlaceBidResponse {
  bid_id: string;
  auction_id: string;
  amount: number;
  current_price: number;
  bid_count: number;
  end_time: string;
  extended_count: number;
  extended: boolean;
  server_time: string;
}

export interface MyBidAuctionItem {
  auction_id: string;
  title: string;
  category: string;
  image_url: string | null;
  current_price: number;
  my_highest_bid: number;
  bid_count: number;
  end_time: string;
  status: AuctionStatus;
  state: "winning" | "outbid" | "won" | "lost";
  server_time: string;
}

export interface UploadResponse {
  key: string;
  public_url: string;
}

export const AUCTION_CATEGORIES = [
  "Watches",
  "Cameras",
  "Furniture",
  "Books",
  "Ceramics",
  "Instruments",
  "Art",
  "Other",
] as const;
