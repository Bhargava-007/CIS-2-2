import { Link } from "react-router-dom";
import { formatINR, formatTimeRemaining } from "@/lib/format";
import type { AuctionListItem } from "@/types/api";

export interface AuctionCardProps {
  auction: AuctionListItem;
  nowMs: number;
}

export function AuctionCard({ auction, nowMs }: AuctionCardProps) {
  const timeInfo =
    auction.status === "ended"
      ? { label: "Ended", isUrgent: false, isEnded: true }
      : formatTimeRemaining(auction.end_time, nowMs);

  return (
    <Link
      to={`/auctions/${auction.id}`}
      className="group flex flex-col overflow-hidden rounded-[8px] border border-border bg-surface transition-colors duration-150 ease-out hover:border-border-strong"
    >
      <div className="aspect-[4/3] w-full overflow-hidden bg-surface-sunken">
        {auction.image_url ? (
          <img
            src={auction.image_url}
            alt={auction.title}
            loading="lazy"
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-xs text-fg-tertiary">
            {auction.category}
          </div>
        )}
      </div>

      <div className="flex flex-1 flex-col justify-between gap-4 p-4">
        <div>
          <p className="text-xs text-fg-tertiary">{auction.category}</p>
          <h2 className="mt-1 line-clamp-2 break-words font-sans text-base font-medium leading-snug text-fg group-hover:text-accent">
            {auction.title}
          </h2>
        </div>

        <div className="flex items-end justify-between border-t border-border pt-3">
          <div>
            <p className="text-xs text-fg-tertiary">
              {auction.bid_count > 0 ? "Current bid" : "Starting bid"}
            </p>
            <p className="font-serif text-xl font-medium tabular-nums text-fg">
              {formatINR(auction.current_price)}
            </p>
          </div>

          <div className="text-right">
            <p
              className={`text-xs font-medium tabular-nums ${
                timeInfo.isUrgent
                  ? "rounded-[6px] bg-warning-subtle px-2 py-0.5 text-warning"
                  : "text-fg-secondary"
              }`}
            >
              {timeInfo.label}
            </p>
            <p className="mt-1 text-xs tabular-nums text-fg-tertiary">
              {auction.bid_count} {auction.bid_count === 1 ? "bid" : "bids"}
            </p>
          </div>
        </div>
      </div>
    </Link>
  );
}
