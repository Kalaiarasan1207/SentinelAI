import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getIncidentById, updateIncidentStatus } from "@/api/incidents";
import { IncidentSeverityBadge } from "@/components/incidents/IncidentSeverityBadge";
import { IncidentStatusBadge } from "@/components/incidents/IncidentStatusBadge";
import { IncidentTimeline } from "@/components/incidents/IncidentTimeline";
import { Loading } from "@/components/Loading";
import { ErrorState } from "@/components/ErrorState";
import { INCIDENT_STATUSES } from "@/types";

function formatTimestamp(value?: string | null): string {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

function formatLabel(value?: string | null): string {
  if (!value) return "—";
  return value
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function IncidentDetailPage() {
  const { incidentId } = useParams<{ incidentId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["incident", incidentId],
    queryFn: () => getIncidentById(incidentId!),
    enabled: !!incidentId,
  });

  const statusMutation = useMutation({
    mutationFn: (status: string) => updateIncidentStatus(incidentId!, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["incident", incidentId] });
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alert-statistics"] });
    },
  });

  if (query.isLoading) return <Loading label="Loading incident..." />;
  if (query.isError || !query.data) {
    return (
      <ErrorState
        title="Couldn't load incident"
        message="This incident may not exist, or the backend is unreachable."
        onRetry={() => query.refetch()}
      />
    );
  }

  const incident = query.data;
  const logContext = incident.evidence?.log_context ?? {};

  return (
    <div className="space-y-6">
      <button
        onClick={() => navigate("/incidents")}
        className="text-xs text-muted hover:text-white"
      >
        ← Back to Incidents
      </button>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-white">{incident.title}</h2>
          <div className="mt-2 flex items-center gap-2">
            <IncidentSeverityBadge severity={incident.severity} />
            <IncidentStatusBadge status={incident.status} />
            <span className="text-xs text-muted">Risk Score: {incident.risk_score ?? "—"}</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={incident.status}
            onChange={(e) => statusMutation.mutate(e.target.value)}
            disabled={statusMutation.isPending}
            className="rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-white outline-none focus:border-primary"
          >
            {INCIDENT_STATUSES.map((s) => (
              <option key={s} value={s}>
                {formatLabel(s)}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-border bg-surface p-5">
          <h3 className="mb-4 text-sm font-semibold text-white">Details</h3>
          <dl className="space-y-2.5 text-sm">
            <div className="flex justify-between">
              <dt className="text-muted">Threat Type</dt>
              <dd className="text-white">{formatLabel(incident.threat_type)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-muted">Detection Source</dt>
              <dd className="text-white">{formatLabel(incident.detection_source)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-muted">Detected At</dt>
              <dd className="text-white">{formatTimestamp(incident.detected_at)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-muted">Username</dt>
              <dd className="text-white">{logContext.username ?? "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-muted">Hostname</dt>
              <dd className="text-white">{logContext.hostname ?? "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-muted">Source IP</dt>
              <dd className="text-white">{logContext.source_ip ?? "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-muted">Event Type</dt>
              <dd className="text-white">{logContext.event_type ?? "—"}</dd>
            </div>
          </dl>

          {incident.evidence?.matched_fields && (
            <div className="mt-4">
              <span className="text-xs uppercase tracking-wide text-muted">Matched Fields</span>
              <pre className="mt-1 max-h-48 overflow-auto rounded-md bg-surface-alt p-3 text-xs text-muted">
                {JSON.stringify(incident.evidence.matched_fields, null, 2)}
              </pre>
            </div>
          )}
        </div>

        <div className="rounded-lg border border-border bg-surface p-5">
          <h3 className="mb-4 text-sm font-semibold text-white">Timeline</h3>
          <IncidentTimeline timeline={incident.timeline} />
        </div>
      </div>
    </div>
  );
}