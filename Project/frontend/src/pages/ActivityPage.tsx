import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Badge, type BadgeVariant } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from "@/components/ui/Table";
import { Tabs } from "@/components/ui/Tabs";
import { api } from "@/lib/api";
import { useCurrentUser } from "@/lib/auth";
import { formatDateTime, formatINR } from "@/lib/format";

const STATE_BADGE: Record<
  "winning" | "outbid" | "won" | "lost",
  { label: string; variant: BadgeVariant }
> = {
  winning: { label: "Winning", variant: "accent" },
  outbid: { label: "Outbid", variant: "danger" },
  won: { label: "Won", variant: "accent" },
  lost: { label: "Lost", variant: "neutral" },
};

export function ActivityPage() {
  const { data: user, isLoading: userLoading } = useCurrentUser();
  const [tab, setTab] = useState("bids");

  const bidsQuery = useQuery({
    queryKey: ["auctions", "me", "bids"],
    queryFn: () => api.auctions.myBids(),
    enabled: Boolean(user),
  });

  const listingsQuery = useQuery({
    queryKey: ["auctions", "me", "listings"],
    queryFn: () => api.auctions.myListings(),
    enabled: Boolean(user),
  });

  if (userLoading) {
    return <Skeleton className="h-48 w-full" />;
  }

  if (!user) {
    return (
      <div className="max-w-md rounded-[8px] border border-border bg-surface p-6">
        <h1 className="font-serif text-2xl font-medium text-fg">Sign in to view activity</h1>
        <p className="mt-1.5 text-sm text-fg-secondary">
          Track your active bids, won lots, and listings in one place.
        </p>
        <div className="mt-4">
          <Link to="/login" state={{ from: "/activity" }}>
            <Button>Sign in</Button>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-serif text-3xl font-medium text-fg">My activity</h1>

      <Tabs
        value={tab}
        onValueChange={setTab}
        items={[
          {
            value: "bids",
            label: "My bids",
            content: bidsQuery.isLoading ? (
              <Skeleton className="h-40 w-full" />
            ) : bidsQuery.isError ? (
              <div className="rounded-[8px] border border-border bg-surface p-6">
                <p className="text-sm text-fg-secondary">Unable to load your bids.</p>
                <Button
                  variant="secondary"
                  size="sm"
                  className="mt-3"
                  onClick={() => void bidsQuery.refetch()}
                >
                  Retry
                </Button>
              </div>
            ) : !bidsQuery.data || bidsQuery.data.length === 0 ? (
              <div className="rounded-[8px] border border-border bg-surface p-6">
                <p className="text-sm text-fg-secondary">You have not placed any bids yet.</p>
                <Link to="/" className="mt-3 inline-block">
                  <Button variant="secondary" size="sm">
                    Browse catalogue
                  </Button>
                </Link>
              </div>
            ) : (
              <Table>
                <TableHead>
                  <TableRow>
                    <TableHeaderCell>Lot</TableHeaderCell>
                    <TableHeaderCell>My bid</TableHeaderCell>
                    <TableHeaderCell>Current price</TableHeaderCell>
                    <TableHeaderCell>Status</TableHeaderCell>
                    <TableHeaderCell>Ends</TableHeaderCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {bidsQuery.data.map((item) => {
                    const badge = STATE_BADGE[item.state];
                    return (
                      <TableRow key={item.auction_id}>
                        <TableCell>
                          <Link
                            to={`/auctions/${item.auction_id}`}
                            className="font-medium text-fg hover:text-accent"
                          >
                            {item.title}
                          </Link>
                        </TableCell>
                        <TableCell className="tabular-nums">
                          {formatINR(item.my_highest_bid)}
                        </TableCell>
                        <TableCell className="tabular-nums font-medium">
                          {formatINR(item.current_price)}
                        </TableCell>
                        <TableCell>
                          <Badge variant={badge.variant}>{badge.label}</Badge>
                        </TableCell>
                        <TableCell className="text-fg-secondary">
                          {formatDateTime(item.end_time)}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            ),
          },
          {
            value: "listings",
            label: "My listings",
            content: listingsQuery.isLoading ? (
              <Skeleton className="h-40 w-full" />
            ) : listingsQuery.isError ? (
              <div className="rounded-[8px] border border-border bg-surface p-6">
                <p className="text-sm text-fg-secondary">Unable to load your listings.</p>
                <Button
                  variant="secondary"
                  size="sm"
                  className="mt-3"
                  onClick={() => void listingsQuery.refetch()}
                >
                  Retry
                </Button>
              </div>
            ) : !listingsQuery.data || listingsQuery.data.items.length === 0 ? (
              <div className="rounded-[8px] border border-border bg-surface p-6">
                <p className="text-sm text-fg-secondary">You have not listed any items yet.</p>
                <Link to="/sell" className="mt-3 inline-block">
                  <Button variant="secondary" size="sm">
                    List an item
                  </Button>
                </Link>
              </div>
            ) : (
              <Table>
                <TableHead>
                  <TableRow>
                    <TableHeaderCell>Lot</TableHeaderCell>
                    <TableHeaderCell>Current price</TableHeaderCell>
                    <TableHeaderCell>Bids</TableHeaderCell>
                    <TableHeaderCell>Status</TableHeaderCell>
                    <TableHeaderCell>Ends</TableHeaderCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {listingsQuery.data.items.map((item) => (
                    <TableRow key={item.id}>
                      <TableCell>
                        <Link
                          to={`/auctions/${item.id}`}
                          className="font-medium text-fg hover:text-accent"
                        >
                          {item.title}
                        </Link>
                      </TableCell>
                      <TableCell className="tabular-nums font-medium">
                        {formatINR(item.current_price)}
                      </TableCell>
                      <TableCell className="tabular-nums">{item.bid_count}</TableCell>
                      <TableCell>
                        <Badge variant="neutral">
                          {item.status === "ended" ? "Ended" : "Live"}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-fg-secondary">
                        {formatDateTime(item.end_time)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ),
          },
        ]}
      />
    </div>
  );
}
