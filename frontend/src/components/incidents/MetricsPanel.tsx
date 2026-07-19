import { useQuery } from "@tanstack/react-query";
import { getMetrics } from "@/api/metrics";
import { Loading } from "@/components/Loading";

function formatSeconds(value?: number | null): string {
  if (value === null || value === undefined) return "—";
  if (value < 60) return `${value.toFixed(0)}s`;
  if (value < 3600) return `${(value / 60).toFixed(1)}m`;
  return `${(value / 3600).toFixed(1)}h`;
}

function formatMs(value?: number | null): string {
  if (value === null || value === undefined) return "—";
  return `${value.toFixed(0)}ms`;
}

export function MetricsPanel() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["metrics"],
    queryFn: getMetrics,
    refetchInterval: 30_000,
  });

  if (isLoading) return <Loading label="Loading metrics..." />;
  if (isError || !data) return null;

  const topSeverity = [...data.severity_distribution].sort((a, b) => b.count - a.count)[0];

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-white">Platform Metrics</h3>
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <MetricCard title="Total Logs" value={data.total_logs.toLocaleString()} />
        <MetricCard title="Total Detections" value={data.total_detections.toLocaleString()} />
        <MetricCard title="Total Incidents" value={data.total_incidents.toLocaleString()} />
        <MetricCard
          title="Top Severity"
          value={topSeverity ? `${topSeverity.severity} (${topSeverity.count})` : "—"}
        />
        <MetricCard
          title="Avg Detection Latency"
          value={formatMs(data.detection_latency.average_ms)}
        />
        <MetricCard
          title="Avg Response Time"
          value={formatSeconds(data.average_response_time_seconds)}
        />
      </div>
    </div>
  );
}

function MetricCard({ title, value }: { title: string; value: string }) {
  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <p className="text-xs uppercase tracking-wide text-muted">{title}</p>
      <p className="mt-1 truncate text-lg font-semibold text-white">{value}</p>
    </div>
  );
}