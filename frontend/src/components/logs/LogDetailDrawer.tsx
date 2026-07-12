import { useMutation, useQueryClient } from "@tanstack/react-query";
import { deleteLog } from "@/api/logs";
import { SeverityBadge } from "@/components/logs/SeverityBadge";
import type { LogEntry } from "@/types";

interface LogDetailDrawerProps {
  log: LogEntry | null;
  onClose: () => void;
}

function DetailRow({ label, value }: { label: string; value?: string | null }) {
  return (
    <div className="flex flex-col gap-0.5 border-b border-border/60 py-2.5">
      <span className="text-xs uppercase tracking-wide text-muted">{label}</span>
      <span className="text-sm text-white break-all">{value || "—"}</span>
    </div>
  );
}

export function LogDetailDrawer({ log, onClose }: LogDetailDrawerProps) {
  const queryClient = useQueryClient();

  const deleteMutation = useMutation({
    mutationFn: () => deleteLog(log!.log_id, log!.index ?? undefined),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["logs"] });
      queryClient.invalidateQueries({ queryKey: ["log-statistics"] });
      onClose();
    },
  });

  if (!log) return null;

  let prettyRawLog = log.raw_log ?? "";
  try {
    prettyRawLog = JSON.stringify(JSON.parse(log.raw_log ?? "{}"), null, 2);
  } catch {
    // raw_log wasn't valid JSON; show as-is
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/50" onClick={onClose}>
      <div
        className="flex h-full w-full max-w-md flex-col overflow-y-auto border-l border-border bg-surface p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-base font-semibold text-white">Log Details</h3>
          <button onClick={onClose} className="text-muted hover:text-white">
            ✕
          </button>
        </div>

        <div className="mb-4">
          <SeverityBadge severity={log.severity} />
        </div>

        <DetailRow label="Log ID" value={log.log_id} />
        <DetailRow label="Timestamp" value={log.timestamp} />
        <DetailRow label="Source IP" value={log.source_ip} />
        <DetailRow label="Destination IP" value={log.destination_ip} />
        <DetailRow label="Username" value={log.username} />
        <DetailRow label="Hostname" value={log.hostname} />
        <DetailRow label="Event Type" value={log.event_type} />
        <DetailRow label="Protocol" value={log.protocol} />
        <DetailRow label="Action" value={log.action} />
        <DetailRow label="Message" value={log.message} />
        <DetailRow label="Source File" value={log.source_file} />
        <DetailRow label="Index" value={log.index} />

        <div className="mt-4">
          <span className="text-xs uppercase tracking-wide text-muted">Raw Log</span>
          <pre className="mt-1 max-h-64 overflow-auto rounded-md bg-surface-alt p-3 text-xs text-muted">
            {prettyRawLog}
          </pre>
        </div>

        {deleteMutation.isError && (
          <p className="mt-3 text-xs text-danger">
            {(deleteMutation.error as Error).message}
          </p>
        )}

        <button
          onClick={() => deleteMutation.mutate()}
          disabled={deleteMutation.isPending}
          className="mt-6 rounded-md border border-danger/40 px-4 py-2 text-sm font-medium text-danger hover:bg-danger/10 disabled:opacity-60"
        >
          {deleteMutation.isPending ? "Deleting..." : "Delete Log Entry"}
        </button>
      </div>
    </div>
  );
}