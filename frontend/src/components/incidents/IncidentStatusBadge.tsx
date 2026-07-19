interface IncidentStatusBadgeProps {
  status?: string | null;
}

const STATUS_STYLES: Record<string, string> = {
  detected: "bg-warning/10 text-warning",
  investigating: "bg-primary/10 text-primary",
  resolved: "bg-success/10 text-success",
  closed: "bg-muted/10 text-muted",
  false_positive: "bg-muted/10 text-muted",
};

function formatLabel(value: string): string {
  return value
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function IncidentStatusBadge({ status }: IncidentStatusBadgeProps) {
  const normalized = (status ?? "detected").toLowerCase();
  const style = STATUS_STYLES[normalized] ?? "bg-muted/10 text-muted";

  return (
    <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium ${style}`}>
      {formatLabel(normalized)}
    </span>
  );
}