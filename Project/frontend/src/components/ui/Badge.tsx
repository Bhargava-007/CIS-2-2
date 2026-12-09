import type { ReactNode } from "react";

export type BadgeVariant = "neutral" | "accent" | "warning" | "danger";

export interface BadgeProps {
  variant?: BadgeVariant;
  children: ReactNode;
  className?: string;
}

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  neutral: "bg-surface-sunken text-fg-secondary border border-border",
  accent: "bg-accent-subtle text-accent border border-accent/20",
  warning: "bg-warning-subtle text-warning border border-warning/20",
  danger: "bg-danger-subtle text-danger border border-danger/20",
};

export function Badge({ variant = "neutral", children, className = "" }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-[6px] px-2 py-0.5 text-xs font-medium ${VARIANT_CLASSES[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
