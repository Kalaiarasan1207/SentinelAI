import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { listIncidents } from "@/api/incidents";
import { IncidentFiltersBar } from "@/components/incidents/IncidentFiltersBar";
import { IncidentTable } from "@/components/incidents/IncidentTable";
import { Pagination } from "@/components/logs/Pagination";
import { Loading } from "@/components/Loading";
import { ErrorState } from "@/components/ErrorState";
import type { Incident } from "@/types";

const PAGE_SIZE = 20;

export function IncidentsPage() {
  const navigate = useNavigate();
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);

  const query = useQuery({
    queryKey: ["incidents", { status, page }],
    queryFn: () => listIncidents({ status: status || undefined, page, page_size: PAGE_SIZE }),
  });

  function handleStatusChange(value: string) {
    setStatus(value);
    setPage(1);
  }

  function handleRowClick(incident: Incident) {
    navigate(`/incidents/${incident.id}`);
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Incidents</h2>
        <p className="text-sm text-muted">
          Threats detected by Sigma rules and anomaly detection, ranked by risk score.
        </p>
      </div>

      <div className="rounded-lg border border-border bg-surface">
        <div className="flex items-center justify-between border-b border-border p-4">
          <IncidentFiltersBar status={status} onStatusChange={handleStatusChange} />
        </div>

        {query.isLoading ? (
          <Loading label="Loading incidents..." />
        ) : query.isError ? (
          <ErrorState
            title="Couldn't load incidents"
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