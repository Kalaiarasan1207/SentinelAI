import type { Incident } from "@/types";
import { IncidentSeverityBadge } from "@/components/incidents/IncidentSeverityBadge";
import { IncidentStatusBadge } from "@/components/incidents/IncidentStatusBadge";

interface IncidentTableProps {
  incidents: Incident[];
  onRowClick: (incident: Incident) => void;
}

function formatTimestamp(value?: string | null): string {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

function formatThreatType(value?: string | null): string {
  if (!value) return "—";
  return value
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function IncidentTable({ incidents, onRowClick }: IncidentTableProps) {
  if (incidents.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center gap-2 py-16 text-center">
        <p className="text-sm font-medium text-white">No incidents found</p>
        <p className="text-xs text-muted">
          Try adjusting your filters, or run detection from the Alerts page.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-border text-xs uppercase tracking-wide text-muted">
            <th className="px-4 py-3 font-medium">Detected</th>
            <th className="px-4 py-3 font-medium">Severity</th>
            <th className="px-4 py-3 font-medium">Risk Score</th>
            <th className="px-4 py-3 font-medium">Threat Type</th>
            <th className="px-4 py-3 font-medium">Title</th>
            <th className="px-4 py-3 font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {incidents.map((incident) => (
            <tr
              key={incident.id}
              onClick={() => onRowClick(incident)}
              className="cursor-pointer border-b border-border/60 hover:bg-surface-alt"
            >
              <td className="whitespace-nowrap px-4 py-3 text-muted">
                {formatTimestamp(incident.detected_at ?? incident.created_at)}
              </td>
              <td className="px-4 py-3">
                <IncidentSeverityBadge severity={incident.severity} />
              </td>
              <td className="px-4 py-3 text-white">{incident.risk_score ?? "—"}</td>
              <td className="px-4 py-3 text-muted">{formatThreatType(incident.threat_type)}</td>
              <td className="max-w-xs truncate px-4 py-3 text-white">{incident.title}</td>
              <td className="px-4 py-3">
                <IncidentStatusBadge status={incident.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}