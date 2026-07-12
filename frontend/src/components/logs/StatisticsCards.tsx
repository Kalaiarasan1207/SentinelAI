import { useQuery } from "@tanstack/react-query";
import { getLogStatistics } from "@/api/logs";
import { Loading } from "@/components/Loading";

export function StatisticsCards() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["log-statistics"],
    queryFn: () => getLogStatistics(),
  });

  if (isLoading) return <Loading label="Loading statistics..." />;
  if (isError || !data) return null;

  const topSeverity = [...data.by_severity].sort((a, b) => b.count - a.count)[0];
  const today = data.by_day[data.by_day.length - 1];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <StatCard title="Total Logs" value={data.total_logs.toLocaleString()} />
      <StatCard
        title="Most Common Severity"
        value={topSeverity ? `${topSeverity.severity} (${topSeverity.count})` : "—"}
      />
      <StatCard title="Distinct Severities" value={String(data.by_severity.length)} />
      <StatCard title="Latest Day Volume" value={today ? `${today.count} on ${today.date}` : "—"} />
    </div>
  );
}

function StatCard({ title, value }: { title: string; value: string }) {
  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <p className="text-xs uppercase tracking-wide text-muted">{title}</p>
      <p className="mt-1 truncate text-lg font-semibold text-white">{value}</p>
    </div>
  );
}