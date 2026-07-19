import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { label: "Dashboard", to: "/dashboard" },
  { label: "Upload Logs", to: "/logs/upload" },
  { label: "Log Explorer", to: "/logs/explorer" },
  { label: "Search Logs", to: "/logs/search" },
  { label: "Alerts", to: "/alerts" },
  { label: "Incidents", to: "/incidents" },
  { label: "Reports", to: "/reports" },
  { label: "Audit Logs", to: "/audit-logs" },
];

export function Sidebar() {
  return (
    <aside className="flex h-full w-60 flex-col border-r border-border bg-surface">
      <div className="flex items-center gap-2 px-5 py-5">
        <div className="h-7 w-7 rounded bg-primary" />
        <span className="text-lg font-semibold tracking-tight text-white">SentinelAI</span>
      </div>
      <nav className="flex-1 space-y-1 px-3">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `block rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? "bg-surface-alt text-white"
                  : "text-muted hover:bg-surface-alt hover:text-white"
              }`
            }
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-border px-5 py-4 text-xs text-muted">
        Sprint 1 — Foundation Build
      </div>
    </aside>
  );
}