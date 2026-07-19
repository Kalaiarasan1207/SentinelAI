import { apiClient } from "@/api/client";
import type { AlertStatistics, DetectRequest, DetectResponse, IncidentListResponse } from "@/types";

export interface ListAlertsParams {
  page?: number;
  page_size?: number;
}

export async function listAlerts(params: ListAlertsParams): Promise<IncidentListResponse> {
  const { data } = await apiClient.get<IncidentListResponse>("/alerts", { params });
  return data;
}

export async function getAlertStatistics(): Promise<AlertStatistics> {
  const { data } = await apiClient.get<AlertStatistics>("/alerts/statistics");
  return data;
}

export async function runDetection(request: DetectRequest): Promise<DetectResponse> {
  const { data } = await apiClient.post<DetectResponse>("/detect", request);
  return data;
}