import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { listAlerts } from "@/api/alerts";
import { SeverityCards } from "@/components/incidents/SeverityCards";
import { RunDetectionButton } from "@/components/incidents/RunDetectionButton";
import { IncidentTable } from "@/components/incidents/IncidentTable";
import { Pagination } from "@/components/logs/Pagination";
import { Loading } from "@/components/Loading";
import { ErrorState } from "@/components/ErrorState";
import type { Incident } from "@/types";

const PAGE_SIZE = 20;

export function AlertsPage() {
  const navigate = useNavigate();
  const [page, setPage] = useState(1);

  const query = useQuery({
    queryKey: ["alerts", { page }],
    queryFn: () => listAlerts({ page, page_size: PAGE_SIZE }),
  });

  function handleRowClick(incident: Incident) {
    navigate(`/incidents/${incident.id}`);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-white">Alert Dashboard</h2>
          <p className="text-sm text-muted">
            Active incidents requiring attention. Run detection to scan recent logs for new threats.
          </p>
        </div>
        <RunDetectionButton />
      </div>

      <SeverityCards />

      <div className="rounded-lg border border-border bg-surface">
        <div className="border-b border-border p-4">
          <h3 className="text-sm font-semibold text-white">Active Alerts</h3>
        </div>

        {query.isLoading ? (
          <Loading label="Loading alerts..." />
        ) : query.isError ? (
          <ErrorState
            title="Couldn't load alerts"
            message="Check that the backend is running and reachable."
            onRetry={() => query.refetch()}
          />
        ) : (
          <>
            <IncidentTable incidents={query.data?.items ?? []} onRowClick={handleRowClick} />
            <Pagination
              page={page}
              pageSize={PAGE_SIZE}
              total={query.data?.total ?? 0}
              onPageChange={setPage}
            />
          </>
        )}
      </div>
    </div>
  );
}