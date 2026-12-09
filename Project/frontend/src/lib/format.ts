const inrWholeFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

const inrDecimalFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatINR(paise: number): string {
  const rupees = paise / 100;
  if (paise % 100 === 0) {
    return inrWholeFormatter.format(rupees);
  }
  return inrDecimalFormatter.format(rupees);
}

export function formatTimeRemaining(endIso: string, nowMs: number): {
  label: string;
  isUrgent: boolean;
  isEnded: boolean;
} {
  const diffMs = Date.parse(endIso) - nowMs;
  if (diffMs <= 0) {
    return { label: "Ended", isUrgent: false, isEnded: true };
  }

  const totalSeconds = Math.floor(diffMs / 1000);
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;

  const isUrgent = totalSeconds < 3600;

  if (days > 0) {
    return { label: `${days}d ${hours}h`, isUrgent: false, isEnded: false };
  }
  if (hours > 0) {
    return { label: `${hours}h ${minutes}m`, isUrgent: false, isEnded: false };
  }
  if (minutes > 0) {
    return {
      label: `${minutes}m ${String(seconds).padStart(2, "0")}s`,
      isUrgent,
      isEnded: false,
    };
  }
  return { label: `${seconds}s`, isUrgent: true, isEnded: false };
}

export function formatDateTime(iso: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(iso));
}
