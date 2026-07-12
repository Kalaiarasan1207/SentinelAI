import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { listLogs } from "@/api/logs";
import { FiltersBar } from "@/components/logs/FiltersBar";
import { LogTable } from "@/components/logs/LogTable";
import { LogDetailDrawer } from "@/components/logs/LogDetailDrawer";
import { Pagination } from "@/components/logs/Pagination";
import { StatisticsCards } from "@/components/logs/StatisticsCards";
import { Loading } from "@/components/Loading";
import { ErrorState } from "@/components/ErrorState";
import type { LogEntry } from "@/types";

const PAGE_SIZE = 20;

export function LogExplorerPage() {
  const [indexType, setIndexType] = useState("");
  const [severity, setSeverity] = useState("");
  const [page, setPage] = useState(1);
  const [selectedLog, setSelectedLog] = useState<LogEntry | null>(null);

  const query = useQuery({
    queryKey: ["logs", { indexType, severity, page }],
    queryFn: () =>
      listLogs({
        index_type: indexType || undefined,
        severity: severity || undefined,
        page,
        page_size: PAGE_SIZE,
      }),
  });

  function handleFilterChange(setter: (value: string) => void) {
    return (value: string) => {
      setter(value);
      setPage(1);
    };
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Log Explorer</h2>
        <p className="text-sm text-muted">Browse and filter ingested log entries.</p>
      </div>

      <StatisticsCards />

      <div className="rounded-lg border border-border bg-surface">
        <div className="flex items-center justify-between border-b border-border p-4">
          <FiltersBar
            indexType={indexType}
            severity={severity}
            onIndexTypeChange={handleFilterChange(setIndexType)}
            onSeverityChange={handleFilterChange(setSeverity)}
          />
        </div>

        {query.isLoading ? (
          <Loading label="Loading logs..." />
        ) : query.isError ? (
          <ErrorState
            title="Couldn't load logs"
            message="Check that OpenSearch is running and reachable."
            onRetry={() => query.refetch()}
          />
        ) : (
          <>
            <LogTable logs={query.data?.items ?? []} onRowClick={setSelectedLog} />
            <Pagination
              page={page}
              pageSize={PAGE_SIZE}
              total={query.data?.total ?? 0}
              onPageChange={setPage}
            />
          </>
        )}
      </div>

      <LogDetailDrawer log={selectedLog} onClose={() => setSelectedLog(null)} />
    </div>
  );
}