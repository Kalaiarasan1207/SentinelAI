import { apiClient } from "@/api/client";
import type { HealthResponse, VersionResponse } from "@/types";

export async function getHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>("/health");
  return data;
}

export async function getVersion(): Promise<VersionResponse> {
  const { data } = await apiClient.get<VersionResponse>("/version");
  return data;
}
