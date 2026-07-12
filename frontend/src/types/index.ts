export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  role: "admin" | "analyst" | "viewer" | string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface HealthResponse {
  status: string;
  environment: string;
  database: string;
}

export interface VersionResponse {
  app_name: string;
  version: string;
  environment: string;
}

export interface ApiErrorEnvelope {
  detail: string;
  error_code: string;
  path: string;
}

export type LogIndexType = "system_logs" | "security_logs" | "application_logs" | "network_logs";

export const LOG_INDEX_TYPES: LogIndexType[] = [
  "system_logs",
  "security_logs",
  "application_logs",
  "network_logs",
];

export const SEVERITY_LEVELS = [
  "emergency",
  "alert",
  "critical",
  "error",
  "warning",
  "notice",
  "informational",
  "debug",
] as const;

export type Severity = (typeof SEVERITY_LEVELS)[number];

export interface LogEntry {
  log_id: string;
  upload_id?: string | null;
  timestamp: string;
  ingested_at?: string | null;
  source_ip?: string | null;
  destination_ip?: string | null;
  username?: string | null;
  hostname?: string | null;
  event_type?: string | null;
  severity?: string | null;
  protocol?: string | null;
  action?: string | null;
  message?: string | null;
  raw_log?: string | null;
  source_file?: string | null;
  source_format?: string | null;
  index?: string | null;
}

export interface LogListResponse {
  items: LogEntry[];
  total: number;
  page: number;
  page_size: number;
}

export interface SeverityCount {
  severity: string;
  count: number;
}

export interface DailyCount {
  date: string;
  count: number;
}

export interface LogStatistics {
  total_logs: number;
  by_severity: SeverityCount[];
  by_day: DailyCount[];
  index_type?: string | null;
}

export interface LogUpload {
  id: string;
  filename: string;
  file_size_bytes: number;
  file_format: string;
  index_type: string;
  status: "pending" | "processing" | "completed" | "failed";
  total_records?: number | null;
  indexed_records?: number | null;
  failed_records?: number | null;
  error_message?: string | null;
  uploaded_at: string;
  completed_at?: string | null;
}