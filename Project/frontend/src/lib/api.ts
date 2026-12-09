import type {
  ApiErrorEnvelope,
  AuctionDetail,
  AuctionListResponse,
  AuctionState,
  MyBidAuctionItem,
  PlaceBidResponse,
  UploadResponse,
  User,
} from "@/types/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export class ApiError extends Error {
  public readonly status: number;
  public readonly code: string;
  public readonly details: Record<string, unknown> | unknown[] | null;

  constructor(
    status: number,
    code: string,
    message: string,
    details: Record<string, unknown> | unknown[] | null = null,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: "include",
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const parsed: unknown = text ? JSON.parse(text) : null;

  if (!response.ok) {
    if (
      parsed &&
      typeof parsed === "object" &&
      "error" in parsed &&
      parsed.error &&
      typeof parsed.error === "object"
    ) {
      const env = parsed as ApiErrorEnvelope;
      throw new ApiError(
        response.status,
        env.error.code,
        env.error.message,
        env.error.details ?? null,
      );
    }
    throw new ApiError(response.status, `HTTP_${response.status}`, "Request failed");
  }

  return parsed as T;
}

export interface AuctionQueryParams {
  status?: "live" | "ended" | "all";
  category?: string;
  q?: string;
  ending_soon?: boolean;
  sort?: "ending_soonest" | "newest" | "price_asc" | "price_desc";
  page?: number;
  page_size?: number;
}

export const api = {
  auth: {
    me: () => request<User>("/auth/me"),
    login: (payload: { email: string; password: string }) =>
      request<User>("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
    register: (payload: { email: string; display_name: string; password: string }) =>
      request<User>("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
    logout: () => request<void>("/auth/logout", { method: "POST" }),
  },
  auctions: {
    list: (params: AuctionQueryParams = {}) => {
      const sp = new URLSearchParams();
      if (params.status) sp.set("status", params.status);
      if (params.category) sp.set("category", params.category);
      if (params.q) sp.set("q", params.q);
      if (params.ending_soon) sp.set("ending_soon", "true");
      if (params.sort) sp.set("sort", params.sort);
      if (params.page) sp.set("page", String(params.page));
      if (params.page_size) sp.set("page_size", String(params.page_size));
      const qs = sp.toString();
      return request<AuctionListResponse>(`/auctions${qs ? `?${qs}` : ""}`);
    },
    get: (id: string) => request<AuctionDetail>(`/auctions/${id}`),
    state: (id: string) => request<AuctionState>(`/auctions/${id}/state`),
    create: (payload: {
      title: string;
      description: string;
      category: string;
      image_key: string | null;
      start_price: number;
      min_increment: number;
      end_time: string;
    }) => request<AuctionDetail>("/auctions", { method: "POST", body: JSON.stringify(payload) }),
    placeBid: (auctionId: string, amount: number) =>
      request<PlaceBidResponse>(`/auctions/${auctionId}/bids`, {
        method: "POST",
        body: JSON.stringify({ amount }),
      }),
    myListings: (page = 1) => request<AuctionListResponse>(`/auctions/me/listings?page=${page}`),
    myBids: () => request<MyBidAuctionItem[]>("/auctions/me/bids"),
  },
  uploads: {
    uploadImage: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return request<UploadResponse>("/uploads", { method: "POST", body: form });
    },
  },
};
