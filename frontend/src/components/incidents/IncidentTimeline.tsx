import type { TimelineEntry } from "@/types";

interface IncidentTimelineProps {
  timeline?: TimelineEntry[] | null;
}

function formatTimestamp(value?: string): string {
  if (!value) return "";
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

function formatEventLabel(event?: string): string {
  if (!event) return "Event";
  return event
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function IncidentTimeline({ timeline }: IncidentTimelineProps) {
  if (!timeline || timeline.length === 0) {
    return <p className="text-xs text-muted">No timeline events recorded yet.</p>;
  }

  return (
    <ol className="space-y-4">
      {timeline.map((entry, index) => (
        <li key={index} className="relative border-l border-border pl-4">
          <div className="absolute -left-[5px] top-1 h-2.5 w-2.5 rounded-full bg-primary" />
          <p className="text-sm font-medium text-white">{formatEventLabel(entry.event)}</p>
          {entry.description && <p className="text-xs text-muted">{entry.description}</p>}
          {entry.timestamp && (
            <p className="mt-0.5 text-xs text-muted/70">{formatTimestamp(entry.timestamp)}</p>
          )}
        </li>
      ))}
    </ol>
  );
}