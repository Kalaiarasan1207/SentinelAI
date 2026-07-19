interface IncidentSeverityBadgeProps {
  severity?: string | null;
}

const SEVERITY_STYLES: Record<string, string> = {
  critical: "bg-danger/20 text-danger",
  high: "bg-danger/10 text-danger",
  medium: "bg-warning/10 text-warning",
  low: "bg-primary/10 text-primary",
  informational: "bg-muted/10 text-muted",
};

export function IncidentSeverityBadge({ severity }: IncidentSeverityBadgeProps) {
  const normalized = (severity ?? "informational").toLowerCase();
  const style = SEVERITY_STYLES[normalized] ?? "bg-muted/10 text-muted";

  return (
    <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${style}`}>
      {normalized}
    </span>
  );
}