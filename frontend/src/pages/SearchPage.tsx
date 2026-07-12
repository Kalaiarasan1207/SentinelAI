import { useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { searchLogs } from "@/api/logs";
import { FiltersBar } from "@/components/logs/FiltersBar";
import { LogTable } from "@/components/logs/LogTable";
import { LogDetailDrawer } from "@/components/logs/LogDetailDrawer";
import { Pagination } from "@/components/logs/Pagination";
import { Loading } from "@/components/Loading";
import { ErrorState } from "@/components/ErrorState";
import type { LogEntry } from "@/types";

const PAGE_SIZE = 20;

export function SearchPage() {
  const [inputValue, setInputValue] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [indexType, setIndexType] = useState("");
  const [severity, setSeverity] = useState("");
  const [page, setPage] = useState(1);
  const [selectedLog, setSelectedLog] = useState<LogEntry | null>(null);

  const query = useQuery({
    queryKey: ["logs-search", { submittedQuery, indexType, severity, page }],
    queryFn: () =>
      searchLogs({
        q: submittedQuery,
        index_type: indexType || undefined,
        severity: severity || undefined,
        page,
        page_size: PAGE_SIZE,
      }),
    enabled: submittedQuery.length > 0,
  });

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (inputValue.trim().length === 0) return;
    setSubmittedQuery(inputValue.trim());
    setPage(1);
  }

  function handleFilterChange(setter: (value: string) => void) {
    return (value: string) => {
      setter(value);
      setPage(1);
    };
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Search Logs</h2>
        <p className="text-sm text-muted">
          Full-text search across messages, usernames, hostnames, and event types.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="flex gap-3">
        <input
          type="text"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          placeholder="Search logs, e.g. 'failed login' or a hostname..."
          className="flex-1 rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-white outline-none focus:border-primary"
        />
        <button
          type="submit"
          className="rounded-md bg-primary px-5 py-2 text-sm font-medium text-white hover:bg-primary-hover"
        >
          Search
        </button>
      </form>

      <div className="rounded-lg border border-border bg-surface">
        <div className="flex items-center justify-between border-b border-border p-4">
          <FiltersBar
            indexType={indexType}
            severity={severity}
            onIndexTypeChange={handleFilterChange(setIndexType)}
            onSeverityChange={handleFilterChange(setSeverity)}
          />
        </div>

        {!submittedQuery ? (
          <div className="py-16 text-center text-sm text-muted">
            Enter a search term above to find matching log entries.
          </div>
        ) : query.isLoading ? (
          <Loading label="Searching..." />
        ) : query.isError ? (
          <ErrorState
            title="Search failed"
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