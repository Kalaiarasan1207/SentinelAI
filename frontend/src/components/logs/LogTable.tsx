import type { LogEntry } from "@/types";
import { SeverityBadge } from "@/components/logs/SeverityBadge";

interface LogTableProps {
  logs: LogEntry[];
  onRowClick: (log: LogEntry) => void;
}

function formatTimestamp(value: string): string {
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

export function LogTable({ logs, onRowClick }: LogTableProps) {
  if (logs.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center gap-2 py-16 text-center">
        <p className="text-sm font-medium text-white">No log entries found</p>
        <p className="text-xs text-muted">Try adjusting your filters or upload a log file.</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-border text-xs uppercase tracking-wide text-muted">
            <th className="px-4 py-3 font-medium">Timestamp</th>
            <th className="px-4 py-3 font-medium">Severity</th>
            <th className="px-4 py-3 font-medium">Host</th>
            <th className="px-4 py-3 font-medium">User</th>
            <th className="px-4 py-3 font-medium">Event Type</th>
            <th className="px-4 py-3 font-medium">Message</th>
          </tr>
        </thead>
        <tbody>
          {logs.map((log) => (
            <tr
              key={log.log_id}
              onClick={() => onRowClick(log)}
              className="cursor-pointer border-b border-border/60 hover:bg-surface-alt"
            >
              <td className="whitespace-nowrap px-4 py-3 text-muted">
                {formatTimestamp(log.timestamp)}
              </td>
              <td className="px-4 py-3">
                <SeverityBadge severity={log.severity} />
              </td>
              <td className="px-4 py-3 text-white">{log.hostname ?? "—"}</td>
              <td className="px-4 py-3 text-white">{log.username ?? "—"}</td>
              <td className="px-4 py-3 text-muted">{log.event_type ?? "—"}</td>
              <td className="max-w-xs truncate px-4 py-3 text-white">{log.message ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}