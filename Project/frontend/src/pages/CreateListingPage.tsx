import { zodResolver } from "@hookform/resolvers/zod";
import { type DragEvent, useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import { Button, buttonClasses } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { Textarea } from "@/components/ui/Textarea";
import { useToast } from "@/components/ui/Toast";
import { api, ApiError } from "@/lib/api";
import { useCurrentUser } from "@/lib/auth";
import { formatINR } from "@/lib/format";
import { AUCTION_CATEGORIES } from "@/types/api";

const createListingSchema = z.object({
  title: z.string().min(3, "Title must be at least 3 characters.").max(160),
  category: z.string().min(2, "Select a category."),
  description: z.string().min(10, "Description must be at least 10 characters.").max(5000),
  start_price_rupees: z.coerce.number().int("Use whole rupees.").positive("Enter a starting price."),
  min_increment_rupees: z.coerce
    .number()
    .int("Use whole rupees.")
    .positive("Enter a minimum increment."),
  duration_hours: z.coerce
    .number()
    .int()
    .min(1, "Duration must be at least 1 hour.")
    .max(336, "Duration cannot exceed 14 days (336 hours)."),
});

type CreateListingValues = z.infer<typeof createListingSchema>;

export function CreateListingPage() {
  const { data: user, isLoading: userLoading } = useCurrentUser();
  const navigate = useNavigate();
  const { notify } = useToast();

  const [imageKey, setImageKey] = useState<string | null>(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);
  const [pendingValues, setPendingValues] = useState<CreateListingValues | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [publishing, setPublishing] = useState(false);

  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<CreateListingValues>({
    resolver: zodResolver(createListingSchema),
    mode: "onChange",
    defaultValues: {
      category: "Watches",
      duration_hours: 48,
    },
  });

  async function handleFile(file: File) {
    setUploadError(null);
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setUploadError("Only JPEG, PNG, and WebP images are supported.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setUploadError("Image must be 5 MB or smaller.");
      return;
    }
    setUploading(true);
    try {
      const res = await api.uploads.uploadImage(file);
      setImageKey(res.key);
      setImagePreviewUrl(res.public_url);
    } catch (err) {
      setUploadError(err instanceof ApiError ? err.message : "Failed to upload image.");
    } finally {
      setUploading(false);
    }
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) {
      void handleFile(file);
    }
  }

  function onReviewSubmit(values: CreateListingValues) {
    setSubmitError(null);
    setPendingValues(values);
    setReviewOpen(true);
  }

  async function handlePublish() {
    if (!pendingValues) return;
    setPublishing(true);
    setSubmitError(null);
    try {
      const endTime = new Date(
        Date.now() + pendingValues.duration_hours * 3600 * 1000,
      ).toISOString();
      const created = await api.auctions.create({
        title: pendingValues.title,
        description: pendingValues.description,
        category: pendingValues.category,
        image_key: imageKey,
        start_price: pendingValues.start_price_rupees * 100,
        min_increment: pendingValues.min_increment_rupees * 100,
        end_time: endTime,
      });
      setReviewOpen(false);
      notify({ title: "Listing published", description: created.title });
      void navigate(`/auctions/${created.id}`);
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "Could not publish listing.");
    } finally {
      setPublishing(false);
    }
  }

  if (userLoading) {
    return <p className="text-sm text-fg-secondary">Checking session...</p>;
  }

  if (!user) {
    return (
      <div className="max-w-md rounded-[8px] border border-border bg-surface p-6">
        <h1 className="font-serif text-2xl font-medium text-fg">Sign in to list an item</h1>
        <p className="mt-1.5 text-sm text-fg-secondary">
          You need an account before creating an auction listing.
        </p>
        <div className="mt-4 flex gap-3">
          <Link to="/login" state={{ from: "/sell" }} className={buttonClasses("primary", "md")}>
            Sign in
          </Link>
          <Link to="/register" className={buttonClasses("secondary", "md")}>
            Register
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-xl">
      <h1 className="font-serif text-3xl font-medium text-fg">List an item</h1>
      <p className="mt-1.5 text-sm text-fg-secondary">
        Provide accurate provenance, condition notes, and pricing in INR.
      </p>

      <form onSubmit={handleSubmit(onReviewSubmit)} className="mt-6 flex flex-col gap-5" noValidate>
        <div className="flex flex-col gap-2">
          <span className="text-sm font-medium text-fg">Photograph</span>
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            className={`flex flex-col items-start gap-3 rounded-[8px] border border-dashed p-5 transition-colors ${
              isDragging ? "border-accent bg-accent-subtle" : "border-border-strong bg-surface"
            }`}
          >
            {imagePreviewUrl ? (
              <img
                src={imagePreviewUrl}
                alt="Listing preview"
                className="aspect-[4/3] w-full max-w-xs rounded-[6px] border border-border object-cover"
              />
            ) : (
              <p className="text-sm text-fg-secondary">
                Drag and drop a JPEG, PNG, or WebP image (max 5 MB), or choose a file.
              </p>
            )}
            <label className="inline-flex cursor-pointer items-center rounded-[6px] border border-border-strong bg-surface px-3 py-1.5 text-sm font-medium text-fg hover:bg-surface-sunken">
              {uploading ? "Uploading..." : imagePreviewUrl ? "Replace image" : "Choose image"}
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="sr-only"
                disabled={uploading}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) void handleFile(f);
                }}
              />
            </label>
          </div>
          {uploadError ? <p className="text-xs text-danger">{uploadError}</p> : null}
        </div>

        <FormField label="Title" htmlFor="sell-title" error={errors.title?.message}>
          <Input
            id="sell-title"
            placeholder="e.g. Seiko 6139-6002 Automatic Chronograph, 1974"
            hasError={Boolean(errors.title)}
            {...register("title")}
          />
        </FormField>

        <FormField label="Category" htmlFor="sell-category" error={errors.category?.message}>
          <Controller
            name="category"
            control={control}
            render={({ field }) => (
              <Select
                id="sell-category"
                value={field.value}
                onValueChange={field.onChange}
                hasError={Boolean(errors.category)}
                options={AUCTION_CATEGORIES.map((c) => ({ value: c, label: c }))}
              />
            )}
          />
        </FormField>

        <FormField
          label="Description"
          htmlFor="sell-description"
          error={errors.description?.message}
        >
          <Textarea
            id="sell-description"
            rows={5}
            placeholder="Condition, dimensions, service history, and provenance..."
            hasError={Boolean(errors.description)}
            {...register("description")}
          />
        </FormField>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            label="Starting price (INR)"
            htmlFor="sell-start-price"
            error={errors.start_price_rupees?.message}
          >
            <Input
              id="sell-start-price"
              type="number"
              min={1}
              step={1}
              className="tabular-nums"
              hasError={Boolean(errors.start_price_rupees)}
              {...register("start_price_rupees")}
            />
          </FormField>

          <FormField
            label="Minimum increment (INR)"
            htmlFor="sell-min-inc"
            error={errors.min_increment_rupees?.message}
          >
            <Input
              id="sell-min-inc"
              type="number"
              min={1}
              step={1}
              className="tabular-nums"
              hasError={Boolean(errors.min_increment_rupees)}
              {...register("min_increment_rupees")}
            />
          </FormField>
        </div>

        <FormField
          label="Duration (hours)"
          htmlFor="sell-duration"
          hint="Between 1 hour and 336 hours (14 days)."
          error={errors.duration_hours?.message}
        >
          <Input
            id="sell-duration"
            type="number"
            min={1}
            max={336}
            className="tabular-nums"
            hasError={Boolean(errors.duration_hours)}
            {...register("duration_hours")}
          />
        </FormField>

        <div className="pt-2">
          <Button type="submit" size="lg" disabled={uploading}>
            Review listing
          </Button>
        </div>
      </form>

      <Dialog
        open={reviewOpen}
        onOpenChange={setReviewOpen}
        title="Review before publishing"
        description="Once a lot receives its first bid, price and details cannot be changed."
      >
        {pendingValues ? (
          <div className="flex flex-col gap-3 text-sm">
            {submitError ? (
              <div className="rounded-[6px] bg-danger-subtle px-3 py-2 text-danger">
                {submitError}
              </div>
            ) : null}
            <div>
              <span className="text-fg-tertiary">Title: </span>
              <span className="font-medium text-fg">{pendingValues.title}</span>
            </div>
            <div>
              <span className="text-fg-tertiary">Category: </span>
              <span className="text-fg">{pendingValues.category}</span>
            </div>
            <div className="tabular-nums">
              <span className="text-fg-tertiary">Starting price: </span>
              <span className="font-medium text-fg">
                {formatINR(pendingValues.start_price_rupees * 100)}
              </span>
            </div>
            <div className="tabular-nums">
              <span className="text-fg-tertiary">Min increment: </span>
              <span className="text-fg">
                {formatINR(pendingValues.min_increment_rupees * 100)}
              </span>
            </div>
            <div className="tabular-nums">
              <span className="text-fg-tertiary">Duration: </span>
              <span className="text-fg">{pendingValues.duration_hours} hours</span>
            </div>
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setReviewOpen(false)}>
                Edit
              </Button>
              <Button onClick={handlePublish} disabled={publishing}>
                {publishing ? "Publishing..." : "Publish lot"}
              </Button>
            </div>
          </div>
        ) : null}
      </Dialog>
    </div>
  );
}
