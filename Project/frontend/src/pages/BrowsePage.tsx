import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AuctionCard } from "@/components/auction/AuctionCard";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/Select";
import { Skeleton } from "@/components/ui/Skeleton";
import { api } from "@/lib/api";
import { AUCTION_CATEGORIES } from "@/types/api";

export function BrowsePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const status = (searchParams.get("status") ?? "live") as "live" | "ended" | "all";
  const category = searchParams.get("category") ?? "all";
  const sort = (searchParams.get("sort") ?? "ending_soonest") as
    | "ending_soonest"
    | "newest"
    | "price_asc"
    | "price_desc";
  const q = searchParams.get("q") ?? "";
  const page = Number(searchParams.get("page") ?? "1") || 1;

  const [nowMs, setNowMs] = useState(() => Date.now());

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["auctions", { status, category, sort, q, page }],
    queryFn: () =>
      api.auctions.list({
        status,
        category: category === "all" ? undefined : category,
        sort,
        q: q || undefined,
        page,
        page_size: 12,
      }),
  });

  useEffect(() => {
    const timer = window.setInterval(() => {
      setNowMs(Date.now());
    }, 1000);
    return () => window.clearInterval(timer);
  }, []);

  const serverOffsetMs = data ? Date.parse(data.server_time) - Date.now() : 0;
  const syncedNowMs = nowMs + serverOffsetMs;

  function updateParam(key: string, value: string) {
    const next = new URLSearchParams(searchParams);
    if (!value || (key === "category" && value === "all")) {
      next.delete(key);
    } else {
      next.set(key, value);
    }
    if (key !== "page") {
      next.delete("page");
    }
    setSearchParams(next);
  }

  function clearFilters() {
    setSearchParams({});
  }

  const hasFilters = status !== "live" || category !== "all" || Boolean(q);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col justify-between gap-4 border-b border-border pb-6 md:flex-row md:items-end">
        <div>
          <h1 className="font-serif text-3xl font-medium text-fg">Catalogue</h1>
          {q ? (
            <p className="mt-1 text-sm text-fg-secondary">
              Showing results for “{q}”{" "}
              <button
                type="button"
                onClick={() => updateParam("q", "")}
                className="ml-2 text-accent underline cursor-pointer"
              >
                Clear search
              </button>
            </p>
          ) : null}
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 md:w-auto">
          <div className="min-w-36">
            <Select
              ariaLabel="Status filter"
              value={status}
              onValueChange={(val) => updateParam("status", val)}
              options={[
                { value: "live", label: "Live lots" },
                { value: "ended", label: "Ended lots" },
                { value: "all", label: "All lots" },
              ]}
            />
          </div>
          <div className="min-w-40">
            <Select
              ariaLabel="Category filter"
              value={category}
              onValueChange={(val) => updateParam("category", val)}
              options={[
                { value: "all", label: "All categories" },
                ...AUCTION_CATEGORIES.map((c) => ({ value: c, label: c })),
              ]}
            />
          </div>
          <div className="min-w-44">
            <Select
              ariaLabel="Sort order"
              value={sort}
              onValueChange={(val) => updateParam("sort", val)}
              options={[
                { value: "ending_soonest", label: "Ending soonest" },
                { value: "newest", label: "Newest listed" },
                { value: "price_asc", label: "Price: low to high" },
                { value: "price_desc", label: "Price: high to low" },
              ]}
            />
          </div>
        </div>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div
              key={idx}
              className="flex flex-col overflow-hidden rounded-[8px] border border-border bg-surface"
            >
              <Skeleton className="aspect-[4/3] w-full rounded-none" />
              <div className="flex flex-col gap-3 p-4">
                <Skeleton className="h-3 w-20" />
                <Skeleton className="h-5 w-4/5" />
                <div className="mt-2 flex justify-between border-t border-border pt-3">
                  <Skeleton className="h-6 w-24" />
                  <Skeleton className="h-5 w-16" />
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : isError ? (
        <div className="rounded-[8px] border border-border bg-surface p-8">
          <h2 className="font-serif text-xl font-medium text-fg">Unable to load catalogue</h2>
          <p className="mt-1 text-sm text-fg-secondary">
            The server could not be reached. Check your connection and try again.
          </p>
          <div className="mt-4">
            <Button variant="secondary" onClick={() => void refetch()}>
              Retry
            </Button>
          </div>
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="rounded-[8px] border border-border bg-surface p-8">
          <h2 className="font-serif text-xl font-medium text-fg">No matching lots</h2>
          <p className="mt-1 text-sm text-fg-secondary">
            {hasFilters
              ? "Try broadening your category, status, or search filters."
              : "There are no active listings at the moment."}
          </p>
          {hasFilters ? (
            <div className="mt-4">
              <Button variant="secondary" onClick={clearFilters}>
                Clear filters
              </Button>
            </div>
          ) : null}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {data.items.map((auction) => (
              <AuctionCard key={auction.id} auction={auction} nowMs={syncedNowMs} />
            ))}
          </div>

          {data.total_pages > 1 ? (
            <div className="flex items-center justify-between border-t border-border pt-6">
              <p className="text-sm tabular-nums text-fg-secondary">
                Page {data.page} of {data.total_pages} ({data.total} lots)
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={data.page <= 1}
                  onClick={() => updateParam("page", String(data.page - 1))}
                >
                  Previous
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={data.page >= data.total_pages}
                  onClick={() => updateParam("page", String(data.page + 1))}
                >
                  Next
                </Button>
              </div>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}
