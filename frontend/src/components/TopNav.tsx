import { useNavigate } from "react-router-dom";
import { setStoredAccessToken } from "@/api/client";

export function TopNav() {
  const navigate = useNavigate();

  function handleLogout() {
    setStoredAccessToken(null);
    navigate("/login");
  }

  return (
    <header className="flex h-16 items-center justify-between border-b border-border bg-surface px-6">
      <div>
        <h1 className="text-sm font-semibold text-white">Security Operations Center</h1>
      </div>
      <div className="flex items-center gap-4">
        <span className="text-xs text-muted">Environment: Local / Development</span>
        <button
          onClick={handleLogout}
          className="rounded-md border border-border px-3 py-1.5 text-xs font-medium text-muted hover:border-danger hover:text-danger"
        >
          Log out
        </button>
      </div>
    </header>
  );
}
