interface PlaceholderPageProps {
  title: string;
  description: string;
}

function PlaceholderPage({ title, description }: PlaceholderPageProps) {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border py-24 text-center">
      <h2 className="text-lg font-semibold text-white">{title}</h2>
      <p className="max-w-md text-sm text-muted">{description}</p>
    </div>
  );
}

export function IncidentsPage() {
  return (
    <PlaceholderPage
      title="Incidents"
      description="Incident detection, investigation, and agent trace views will be implemented in a later sprint."
    />
  );
}

export function ReportsPage() {
  return (
    <PlaceholderPage
      title="Reports"
      description="Generated incident reports will appear here once the Report Generator Agent is implemented."
    />
  );
}

export function AuditLogsPage() {
  return (
    <PlaceholderPage
      title="Audit Logs"
      description="Platform audit trail viewer will be implemented alongside full RBAC user management."
    />
  );
}
