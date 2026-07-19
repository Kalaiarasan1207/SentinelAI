import { useQuery } from "@tanstack/react-query";
import { getAlertStatistics } from "@/api/alerts";
import { Loading } from "@/components/Loading";

const SEVERITY_ORDER = ["critical", "high", "medium", "low", "informational"];

const SEVERITY_ACCENT: Record<string, string> = {
  critical: "border-danger/40",
  high: "border-danger/20",
  medium: "border-warning/30",
  low: "border-primary/30",
  informational: "border-border",
};

export function SeverityCards() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["alert-statistics"],
    queryFn: getAlertStatistics,
  });

  if (isLoading) return <Loading label="Loading alert statistics..." />;
  if (isError || !data) return null;

  const countsBySeverity = new Map(data.by_severity.map((s) => [s.severity, s.count]));

  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
      {SEVERITY_ORDER.map((severity) => (
        <div
          key={severity}
          className={`rounded-lg border bg-surface p-4 ${SEVERITY_ACCENT[severity] ?? "border-border"}`}
        >
          <p className="text-xs uppercase tracking-wide text-muted">{severity}</p>
          <p className="mt-1 text-2xl font-semibold text-white">
            {countsBySeverity.get(severity) ?? 0}
          </p>
        </div>
      ))}
      <div className="col-span-2 rounded-lg border border-border bg-surface p-4 sm:col-span-1">
        <p className="text-xs uppercase tracking-wide text-muted">Total Incidents</p>
        <p className="mt-1 text-2xl font-semibold text-white">{data.total_incidents}</p>
      </div>
    </div>
  );
}