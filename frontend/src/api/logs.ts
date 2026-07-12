import { apiClient } from "@/api/client";
import type { LogEntry, LogListResponse, LogStatistics, LogUpload } from "@/types";

export interface ListLogsParams {
  index_type?: string;
  severity?: string;
  page?: number;
  page_size?: number;
}

export interface SearchLogsParams extends ListLogsParams {
  q: string;
  source_ip?: string;
}

export async function uploadLogFile(file: File, indexType: string): Promise<LogUpload> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("index_type", indexType);

  const { data } = await apiClient.post<LogUpload>("/logs/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function listLogs(params: ListLogsParams): Promise<LogListResponse> {
  const { data } = await apiClient.get<LogListResponse>("/logs", { params });
  return data;
}

export async function searchLogs(params: SearchLogsParams): Promise<LogListResponse> {
  const { data } = await apiClient.get<LogListResponse>("/logs/search", { params });
  return data;
}

export async function getLogStatistics(indexType?: string): Promise<LogStatistics> {
  const { data } = await apiClient.get<LogStatistics>("/logs/statistics", {
    params: indexType ? { index_type: indexType } : {},
  });
  return data;
}

export async function getLogById(logId: string, indexType?: string): Promise<LogEntry> {
  const { data } = await apiClient.get<LogEntry>(`/logs/${logId}`, {
    params: indexType ? { index_type: indexType } : {},
  });
  return data;
}

export async function deleteLog(logId: string, indexType?: string): Promise<void> {
  await apiClient.delete(`/logs/${logId}`, {
    params: indexType ? { index_type: indexType } : {},
  });
}