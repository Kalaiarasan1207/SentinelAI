import { useQuery } from "@tanstack/react-query";
import { getHealth, getVersion } from "@/api/system";
import { Loading } from "@/components/Loading";
import { ErrorState } from "@/components/ErrorState";
import { MetricsPanel } from "@/components/incidents/MetricsPanel";

export function DashboardPage() {
  const healthQuery = useQuery({ queryKey: ["health"], queryFn: getHealth });
  const versionQuery = useQuery({ queryKey: ["version"], queryFn: getVersion });

  if (healthQuery.isLoading || versionQuery.isLoading) {
    return <Loading label="Connecting to SentinelAI backend..." />;
  }

  if (healthQuery.isError || versionQuery.isError) {
    return (
      <ErrorState
        title="Unable to reach backend"
        message="Check that the FastAPI backend is running and reachable at the configured API URL."
        onRetry={() => {
          healthQuery.refetch();
          versionQuery.refetch();
        }}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Dashboard</h2>
        <p className="text-sm text-muted">
          System status and platform-wide detection metrics.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatusCard title="Application" value={versionQuery.data?.app_name ?? "-"} />
        <StatusCard title="Version" value={versionQuery.data?.version ?? "-"} />
        <StatusCard title="Environment" value={versionQuery.data?.environment ?? "-"} />
        <StatusCard title="API Status" value={healthQuery.data?.status ?? "-"} />
        <StatusCard title="Database" value={healthQuery.data?.database ?? "-"} />
      </div>

      <MetricsPanel />
    </div>
  );
}

function StatusCard({ title, value }: { title: string; value: string }) {
  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <p className="text-xs uppercase tracking-wide text-muted">{title}</p>
      <p className="mt-1 text-lg font-semibold text-white">{value}</p>
    </div>
  );
}