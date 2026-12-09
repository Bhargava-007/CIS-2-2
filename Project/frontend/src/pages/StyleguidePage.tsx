import { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { Popover } from "@/components/ui/Popover";
import { Select } from "@/components/ui/Select";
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
import { Textarea } from "@/components/ui/Textarea";
import { useToast } from "@/components/ui/Toast";

export function StyleguidePage() {
  const [selectVal, setSelectVal] = useState("Watches");
  const [tabVal, setTabVal] = useState("bids");
  const [dialogOpen, setDialogOpen] = useState(false);
  const { notify } = useToast();

  return (
    <div className="flex flex-col gap-10">
      <div>
        <h1 className="font-serif text-3xl font-medium text-fg">Design primitives</h1>
        <p className="mt-1 text-sm text-fg-secondary">
          Calm editorial palette, Newsreader display serif, IBM Plex Sans UI, and custom-styled
          Radix primitives.
        </p>
      </div>

      <section className="flex flex-col gap-4 rounded-[8px] border border-border bg-surface p-6">
        <h2 className="font-serif text-xl font-medium">Buttons</h2>
        <div className="flex flex-wrap items-center gap-3">
          <Button variant="primary">Place bid</Button>
          <Button variant="secondary">Watch lot</Button>
          <Button variant="ghost">Cancel</Button>
          <Button variant="primary" disabled>
            Disabled
          </Button>
          <Button variant="primary" size="sm">
            Small
          </Button>
          <Button variant="secondary" size="lg">
            Large
          </Button>
        </div>
      </section>

      <section className="flex flex-col gap-4 rounded-[8px] border border-border bg-surface p-6">
        <h2 className="font-serif text-xl font-medium">Badges</h2>
        <div className="flex flex-wrap items-center gap-3">
          <Badge variant="neutral">Live</Badge>
          <Badge variant="accent">You are winning</Badge>
          <Badge variant="warning">Ending soon</Badge>
          <Badge variant="danger">Outbid</Badge>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-6 rounded-[8px] border border-border bg-surface p-6 md:grid-cols-2">
        <FormField label="Bid amount (INR)" htmlFor="sg-bid" hint="Minimum next bid: ₹1,25,000">
          <Input id="sg-bid" defaultValue="125000" className="tabular-nums" />
        </FormField>

        <FormField
          label="Invalid bid"
          htmlFor="sg-err"
          error="Bid must be at least ₹1,25,000."
        >
          <Input id="sg-err" defaultValue="110000" hasError className="tabular-nums" />
        </FormField>

        <FormField label="Category" htmlFor="sg-cat">
          <Select
            id="sg-cat"
            value={selectVal}
            onValueChange={setSelectVal}
            options={[
              { value: "Watches", label: "Watches" },
              { value: "Cameras", label: "Cameras" },
              { value: "Furniture", label: "Furniture" },
            ]}
          />
        </FormField>

        <FormField label="Condition notes" htmlFor="sg-desc">
          <Textarea id="sg-desc" placeholder="Describe provenance and condition..." />
        </FormField>
      </section>

      <section className="flex flex-col gap-4 rounded-[8px] border border-border bg-surface p-6">
        <h2 className="font-serif text-xl font-medium">Overlays & feedback</h2>
        <div className="flex flex-wrap items-center gap-3">
          <Dialog
            open={dialogOpen}
            onOpenChange={setDialogOpen}
            title="Confirm listing"
            description="Once published, your listing will be open for bidding immediately."
            trigger={<Button variant="secondary">Open dialog</Button>}
          >
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setDialogOpen(false)}>
                Cancel
              </Button>
              <Button variant="primary" onClick={() => setDialogOpen(false)}>
                Publish
              </Button>
            </div>
          </Dialog>

          <Popover trigger={<Button variant="secondary">Open popover</Button>}>
            <p className="text-sm text-fg-secondary">
              Bids placed in the final two minutes extend the lot by two minutes.
            </p>
          </Popover>

          <Button
            variant="secondary"
            onClick={() =>
              notify({
                title: "Bid recorded",
                description: "Your bid of ₹1,25,000 is currently leading.",
              })
            }
          >
            Trigger toast
          </Button>
        </div>
      </section>

      <section className="flex flex-col gap-4 rounded-[8px] border border-border bg-surface p-6">
        <h2 className="font-serif text-xl font-medium">Tabs & table</h2>
        <Tabs
          value={tabVal}
          onValueChange={setTabVal}
          items={[
            {
              value: "bids",
              label: "Bid history",
              content: (
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableHeaderCell>Bidder</TableHeaderCell>
                      <TableHeaderCell>Amount</TableHeaderCell>
                      <TableHeaderCell>Time</TableHeaderCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    <TableRow>
                      <TableCell>Aarav K.</TableCell>
                      <TableCell className="tabular-nums font-medium">₹1,25,000</TableCell>
                      <TableCell className="text-fg-secondary">2 minutes ago</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell>Meera N.</TableCell>
                      <TableCell className="tabular-nums font-medium">₹1,20,000</TableCell>
                      <TableCell className="text-fg-secondary">14 minutes ago</TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              ),
            },
            {
              value: "skeleton",
              label: "Loading skeleton",
              content: (
                <div className="flex flex-col gap-3">
                  <Skeleton className="h-5 w-48" />
                  <Skeleton className="h-20 w-full" />
                </div>
              ),
            },
          ]}
        />
      </section>
    </div>
  );
}
