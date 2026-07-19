import { INCIDENT_STATUSES } from "@/types";

interface IncidentFiltersBarProps {
  status: string;
  onStatusChange: (value: string) => void;
}

function formatLabel(value: string): string {
  return value
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function IncidentFiltersBar({ status, onStatusChange }: IncidentFiltersBarProps) {
  return (
    <select
      value={status}
      onChange={(e) => onStatusChange(e.target.value)}
      className="rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-white outline-none focus:border-primary"
    >
      <option value="">All Statuses</option>
      {INCIDENT_STATUSES.map((s) => (
        <option key={s} value={s}>
          {formatLabel(s)}
        </option>
      ))}
    </select>
  );
}