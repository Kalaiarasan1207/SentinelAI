import { Navigate, Route, Routes } from "react-router-dom";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { ProtectedRoute } from "@/routes/ProtectedRoute";
import { LoginPage } from "@/pages/LoginPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { UploadLogsPage } from "@/pages/UploadLogsPage";
import { LogExplorerPage } from "@/pages/LogExplorerPage";
import { SearchPage } from "@/pages/SearchPage";
import { AuditLogsPage, IncidentsPage, ReportsPage } from "@/pages/PlaceholderPages";

export function AppRouter() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/logs/upload" element={<UploadLogsPage />} />
          <Route path="/logs/explorer" element={<LogExplorerPage />} />
          <Route path="/logs/search" element={<SearchPage />} />
          <Route path="/incidents" element={<IncidentsPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/audit-logs" element={<AuditLogsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}