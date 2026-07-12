import { LOG_INDEX_TYPES, SEVERITY_LEVELS } from "@/types";

interface FiltersBarProps {
  indexType: string;
  severity: string;
  onIndexTypeChange: (value: string) => void;
  onSeverityChange: (value: string) => void;
}

function formatLabel(value: string): string {
  return value
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function FiltersBar({
  indexType,
  severity,
  onIndexTypeChange,
  onSeverityChange,
}: FiltersBarProps) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <select
        value={indexType}
        onChange={(e) => onIndexTypeChange(e.target.value)}
        className="rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-white outline-none focus:border-primary"
      >
        <option value="">All Indices</option>
        {LOG_INDEX_TYPES.map((type) => (
          <option key={type} value={type}>
            {formatLabel(type)}
          </option>
        ))}
      </select>

      <select
        value={severity}
        onChange={(e) => onSeverityChange(e.target.value)}
        className="rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-white outline-none focus:border-primary"
      >
        <option value="">All Severities</option>
        {SEVERITY_LEVELS.map((level) => (
          <option key={level} value={level}>
            {formatLabel(level)}
          </option>
        ))}
      </select>
    </div>
  );
}