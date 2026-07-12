interface SeverityBadgeProps {
  severity?: string | null;
}

const SEVERITY_STYLES: Record<string, string> = {
  emergency: "bg-danger/20 text-danger",
  alert: "bg-danger/20 text-danger",
  critical: "bg-danger/20 text-danger",
  error: "bg-danger/10 text-danger",
  warning: "bg-warning/10 text-warning",
  notice: "bg-primary/10 text-primary",
  informational: "bg-muted/10 text-muted",
  debug: "bg-muted/10 text-muted",
};

export function SeverityBadge({ severity }: SeverityBadgeProps) {
  const normalized = (severity ?? "informational").toLowerCase();
  const style = SEVERITY_STYLES[normalized] ?? "bg-muted/10 text-muted";

  return (
    <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${style}`}>
      {normalized}
    </span>
  );
}