import { Navigate, Outlet } from "react-router-dom";
import { getStoredAccessToken } from "@/api/client";

export function ProtectedRoute() {
  const token = getStoredAccessToken();
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return <Outlet />;
}
