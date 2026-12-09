import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { Badge } from "@/components/ui/Badge";
import { Button, buttonClasses } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { Skeleton } from "@/components/ui/Skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from "@/components/ui/Table";
import { api, ApiError } from "@/lib/api";
import { useCurrentUser } from "@/lib/auth";
import { formatDateTime, formatINR, formatTimeRemaining } from "@/lib/format";

export function AuctionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const location = useLocation();
  const queryClient = useQueryClient();
  const { data: user } = useCurrentUser();

  const [nowMs, setNowMs] = useState(() => Date.now());
  const [tabVisible, setTabVisible] = useState(() => !document.hidden);
  const [bidRupees, setBidRupees] = useState("");
  const [bidError, setBidError] = useState<string | null>(null);
  const [bidAnnouncement, setBidAnnouncement] = useState("");
  const [milestoneAnnouncement, setMilestoneAnnouncement] = useState("");
  const [flashPrice, setFlashPrice] = useState(false);
  const prevPriceRef = useRef<number | null>(null);
  const announcedMilestonesRef = useRef<Set<string>>(new Set());

  const {
    data: detail,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ["auctions", "detail", id],
    queryFn: () => api.auctions.get(id!),
    enabled: Boolean(id),
  });

  const isLive = detail?.status === "live";

  const { data: liveState } = useQuery({
    queryKey: ["auctions", "state", id],
    queryFn: () => api.auctions.state(id!),
    enabled: Boolean(id) && Boolean(isLive) && tabVisible,
    refetchInterval: isLive && tabVisible ? 2000 : false,
  });

  useEffect(() => {
    function handleVisibility() {
      setTabVisible(!document.hidden);
    }
    document.addEventListener("visibilitychange", handleVisibility);
    return () => document.removeEventListener("visibilitychange", handleVisibility);
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  const currentPrice = liveState?.current_price ?? detail?.current_price ?? 0;
  const bidCount = liveState?.bid_count ?? detail?.bid_count ?? 0;
  const endTime = liveState?.end_time ?? detail?.end_time ?? "";
  const status = liveState?.status ?? detail?.status ?? "live";
  const extendedCount = liveState?.extended_count ?? detail?.extended_count ?? 0;
  const serverTimeStr = liveState?.server_time ?? detail?.server_time;

  // Refetch full detail (bid history & winner) when bid count or status changes via polling
  useEffect(() => {
    if (!detail || !liveState) return;
    if (liveState.bid_count !== detail.bid_count || liveState.status !== detail.status) {
      void queryClient.invalidateQueries({ queryKey: ["auctions", "detail", id] });
    }
  }, [detail, liveState, id, queryClient]);

  // Flash price for 200ms when currentPrice increases
  useEffect(() => {
    if (prevPriceRef.current !== null && currentPrice > prevPriceRef.current) {
      setFlashPrice(true);
      const t = window.setTimeout(() => setFlashPrice(false), 220);
      prevPriceRef.current = currentPrice;
      return () => window.clearTimeout(t);
    }
    prevPriceRef.current = currentPrice;
    return undefined;
  }, [currentPrice]);

  const serverOffsetMs = serverTimeStr ? Date.parse(serverTimeStr) - Date.now() : 0;
  const syncedNowMs = nowMs + serverOffsetMs;
  const timeInfo =
    status === "ended" || !endTime
      ? { label: "Ended", isUrgent: false, isEnded: true }
      : formatTimeRemaining(endTime, syncedNowMs);

  // Announce countdown milestones via aria-live
  useEffect(() => {
    if (!endTime) return;
    const remainingSec = Math.floor((Date.parse(endTime) - syncedNowMs) / 1000);
    if (status === "ended" || remainingSec <= 0) {
      if (!announcedMilestonesRef.current.has("ended")) {
        announcedMilestonesRef.current.add("ended");
        setMilestoneAnnouncement("Auction has ended.");
      }
      return;
    }
    const thresholds: Array<[number, string, string]> = [
      [3600, "1h", "One hour remaining in this auction."],
      [300, "5m", "Five minutes remaining in this auction."],
      [60, "1m", "One minute remaining in this auction."],
    ];
    for (const [sec, key, msg] of thresholds) {
      if (remainingSec <= sec && !announcedMilestonesRef.current.has(key)) {
        announcedMilestonesRef.current.add(key);
        setMilestoneAnnouncement(msg);
        break;
      }
    }
  }, [endTime, syncedNowMs, status]);

  const minNextBidPaise = detail
    ? bidCount === 0
      ? detail.start_price
      : currentPrice + detail.min_increment
    : 0;

  // Keep default bid input synced if empty or below minimum
  useEffect(() => {
    if (minNextBidPaise > 0) {
      const currentInputPaise = Math.round(Number(bidRupees || 0) * 100);
      if (!bidRupees || currentInputPaise < minNextBidPaise) {
        setBidRupees(String(Math.ceil(minNextBidPaise / 100)));
      }
    }
  }, [minNextBidPaise, bidRupees]);

  const bidMutation = useMutation({
    mutationFn: (amountPaise: number) => api.auctions.placeBid(id!, amountPaise),
    onSuccess: (res) => {
      setBidError(null);
      setBidAnnouncement(
        `Bid accepted for ${formatINR(res.amount)}.${res.extended ? " End time extended by 2 minutes." : ""}`,
      );
      void queryClient.invalidateQueries({ queryKey: ["auctions", "detail", id] });
      void queryClient.invalidateQueries({ queryKey: ["auctions", "state", id] });
    },
    onError: (err) => {
      if (err instanceof ApiError) {
        if (err.code === "BID_TOO_LOW" && err.details && !Array.isArray(err.details)) {
          const minBid = Number(err.details.minimum_bid);
          if (!Number.isNaN(minBid)) {
            setBidError(`Bid must be at least ${formatINR(minBid)}.`);
            return;
          }
        }
        setBidError(err.message);
      } else {
        setBidError("Could not place bid. Please try again.");
      }
    },
  });

  function handleBidSubmit(e: FormEvent) {
    e.preventDefault();
    setBidError(null);
    const parsedRupees = Number(bidRupees);
    if (!Number.isFinite(parsedRupees) || parsedRupees <= 0) {
      setBidError("Enter a valid bid amount in rupees.");
      return;
    }
    const paise = Math.round(parsedRupees * 100);
    if (paise < minNextBidPaise) {
      setBidError(`Minimum next bid is ${formatINR(minNextBidPaise)}.`);
      return;
    }
    bidMutation.mutate(paise);
  }

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <Skeleton className="aspect-[4/3] w-full" />
          <Skeleton className="mt-6 h-8 w-2/3" />
          <Skeleton className="mt-3 h-24 w-full" />
        </div>
        <div className="lg:col-span-5">
          <Skeleton className="h-80 w-full" />
        </div>
      </div>
    );
  }

  if (isError || !detail) {
    return (
      <div className="rounded-[8px] border border-border bg-surface p-8">
        <h1 className="font-serif text-2xl font-medium text-fg">Unable to load lot</h1>
        <p className="mt-1 text-sm text-fg-secondary">
          This lot may have been removed or the server could not be reached.
        </p>
        <div className="mt-4 flex gap-3">
          <Button variant="secondary" onClick={() => void refetch()}>
            Retry
          </Button>
          <Link to="/">
            <Button variant="ghost">Back to catalogue</Button>
          </Link>
        </div>
      </div>
    );
  }

  const isSeller = user?.id === detail.seller.id;
  const isLeading = liveState ? liveState.is_leading : detail.viewer_state === "winning";
  const wasOutbid = !isLeading && detail.viewer_state === "outbid";

  const quickIncrements = [1, 2, 5].map((mult) => ({
    label: `+${formatINR(detail.min_increment * mult)}`,
    targetPaise:
      bidCount === 0
        ? detail.start_price + detail.min_increment * (mult - 1)
        : currentPrice + detail.min_increment * mult,
  }));

  return (
    <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
      <div className="sr-only" aria-live="polite">
        {milestoneAnnouncement} {bidAnnouncement}
      </div>

      <div className="flex flex-col gap-8 lg:col-span-7">
        <div className="aspect-[4/3] w-full overflow-hidden rounded-[8px] border border-border bg-surface-sunken">
          {detail.image_url ? (
            <img
              src={detail.image_url}
              alt={detail.title}
              className="h-full w-full object-cover"
            />
          ) : (
            <div className="flex h-full w-full items-center justify-center text-sm text-fg-tertiary">
              {detail.category}
            </div>
          )}
        </div>

        <section className="flex flex-col gap-3">
          <p className="text-sm text-fg-secondary">{detail.category}</p>
          <h1 className="break-words font-serif text-3xl font-medium leading-tight text-fg">
            {detail.title}
          </h1>
          <p className="whitespace-pre-line text-base leading-relaxed text-fg-secondary">
            {detail.description}
          </p>
          <div className="mt-2 border-t border-border pt-4 text-sm text-fg-secondary">
            Listed by <span className="font-medium text-fg">{detail.seller.display_name}</span>
          </div>
        </section>

        <section className="flex flex-col gap-3">
          <h2 className="font-serif text-xl font-medium text-fg">Bid history</h2>
          {detail.bids.length === 0 ? (
            <p className="text-sm text-fg-secondary">No bids placed yet.</p>
          ) : (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Bidder</TableHeaderCell>
                  <TableHeaderCell>Amount</TableHeaderCell>
                  <TableHeaderCell>Time</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {detail.bids.map((b) => (
                  <TableRow key={b.id}>
                    <TableCell>
                      {b.bidder_name}
                      {b.is_mine ? (
                        <span className="ml-2 text-xs font-medium text-accent">(You)</span>
                      ) : null}
                    </TableCell>
                    <TableCell className="tabular-nums font-medium">
                      {formatINR(b.amount)}
                    </TableCell>
                    <TableCell className="text-fg-secondary">
                      {formatDateTime(b.created_at)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </section>
      </div>

      <aside className="lg:col-span-5">
        <div className="sticky top-6 flex flex-col gap-5 rounded-[8px] border border-border bg-surface p-6">
          <div className="flex items-start justify-between gap-4 border-b border-border pb-4">
            <div>
              <p className="text-xs text-fg-tertiary">
                {status === "ended"
                  ? detail.winning_amount
                    ? "Winning bid"
                    : "Starting price"
                  : bidCount > 0
                    ? "Current bid"
                    : "Starting price"}
              </p>
              <p
                className={`mt-1 inline-block rounded-[6px] px-1 -mx-1 font-serif text-4xl font-medium tabular-nums text-fg ${
                  flashPrice ? "animate-price-flash" : ""
                }`}
              >
                {formatINR(currentPrice)}
              </p>
              <p className="mt-1 text-xs tabular-nums text-fg-secondary">
                {bidCount} {bidCount === 1 ? "bid" : "bids"} · Min increment{" "}
                {formatINR(detail.min_increment)}
              </p>
            </div>

            <div className="text-right">
              {status === "ended" ? (
                <Badge variant="neutral">Ended</Badge>
              ) : (
                <Badge variant={timeInfo.isUrgent ? "warning" : "neutral"}>
                  <span className="tabular-nums">{timeInfo.label}</span>
                </Badge>
              )}
              {extendedCount > 0 ? (
                <p className="mt-1.5 text-xs text-fg-tertiary">
                  Extended {extendedCount}x
                </p>
              ) : null}
            </div>
          </div>

          {status === "ended" ? (
            <div className="rounded-[6px] bg-surface-sunken p-4">
              {detail.winning_amount && detail.winner_name ? (
                <>
                  <p className="text-sm font-medium text-fg">
                    {detail.viewer_state === "won"
                      ? "You won this lot"
                      : `Won by ${detail.winner_name}`}
                  </p>
                  <p className="mt-1 text-sm tabular-nums text-fg-secondary">
                    Final price: {formatINR(detail.winning_amount)}
                  </p>
                </>
              ) : (
                <p className="text-sm font-medium text-fg-secondary">Ended without a sale</p>
              )}
              <p className="mt-2 text-xs text-fg-tertiary">
                Closed {formatDateTime(endTime)}
              </p>
            </div>
          ) : (
            <>
              {isLeading ? (
                <div className="rounded-[6px] border border-accent/25 bg-accent-subtle px-3 py-2 text-sm font-medium text-accent">
                  You are the highest bidder
                </div>
              ) : wasOutbid ? (
                <div className="rounded-[6px] border border-danger/25 bg-danger-subtle px-3 py-2 text-sm font-medium text-danger">
                  You were outbid
                </div>
              ) : null}

              {!user ? (
                <div className="flex flex-col gap-3">
                  <p className="text-sm text-fg-secondary">
                    Sign in to place a bid on this lot. Minimum next bid is{" "}
                    <span className="font-medium tabular-nums text-fg">
                      {formatINR(minNextBidPaise)}
                    </span>
                    .
                  </p>
                  <Link
                    to="/login"
                    state={{ from: location.pathname }}
                    className={buttonClasses("primary", "md", "w-full")}
                  >
                    Sign in to bid
                  </Link>
                </div>
              ) : isSeller ? (
                <p className="text-sm text-fg-secondary">
                  This is your listing. Sellers cannot place bids on their own items.
                </p>
              ) : (
                <form onSubmit={handleBidSubmit} className="flex flex-col gap-4" noValidate>
                  <FormField
                    label="Your bid (INR)"
                    htmlFor="bid-amount-input"
                    hint={`Minimum next bid: ${formatINR(minNextBidPaise)}`}
                    error={bidError ?? undefined}
                  >
                    <Input
                      id="bid-amount-input"
                      type="number"
                      min={Math.ceil(minNextBidPaise / 100)}
                      step={1}
                      value={bidRupees}
                      onChange={(e) => {
                        setBidRupees(e.target.value);
                        setBidError(null);
                      }}
                      hasError={Boolean(bidError)}
                      className="tabular-nums"
                    />
                  </FormField>

                  <div className="grid grid-cols-3 gap-2">
                    {quickIncrements.map((inc) => (
                      <Button
                        key={inc.label}
                        type="button"
                        variant="secondary"
                        size="sm"
                        className="tabular-nums"
                        onClick={() => {
                          setBidRupees(String(Math.ceil(inc.targetPaise / 100)));
                          setBidError(null);
                        }}
                      >
                        {inc.label}
                      </Button>
                    ))}
                  </div>

                  <Button
                    type="submit"
                    size="lg"
                    disabled={bidMutation.isPending || isLeading}
                    className="w-full"
                  >
                    {bidMutation.isPending
                      ? "Placing bid..."
                      : isLeading
                        ? "Leading bid placed"
                        : "Place bid"}
                  </Button>

                  <p className="text-xs text-fg-tertiary">
                    Bids placed within the final 2 minutes extend the closing time by 2 minutes.
                  </p>
                </form>
              )}
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
