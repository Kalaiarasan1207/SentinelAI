import { apiClient } from "@/api/client";
import type { Incident, IncidentListResponse } from "@/types";

export interface ListIncidentsParams {
  status?: string;
  page?: number;
  page_size?: number;
}

export async function listIncidents(params: ListIncidentsParams): Promise<IncidentListResponse> {
  const { data } = await apiClient.get<IncidentListResponse>("/incidents", { params });
  return data;
}

export async function getIncidentById(incidentId: string): Promise<Incident> {
  const { data } = await apiClient.get<Incident>(`/incidents/${incidentId}`);
  return data;
}

export async function updateIncidentStatus(incidentId: string, status: string): Promise<Incident> {
  const { data } = await apiClient.patch<Incident>(`/incidents/${incidentId}`, { status });
  return data;
}