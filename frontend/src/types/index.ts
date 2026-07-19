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

export const INCIDENT_SEVERITIES = ["critical", "high", "medium", "low", "informational"] as const;
export type IncidentSeverity = (typeof INCIDENT_SEVERITIES)[number];

export const INCIDENT_STATUSES = [
  "detected",
  "investigating",
  "resolved",
  "closed",
  "false_positive",
] as const;
export type IncidentStatus = (typeof INCIDENT_STATUSES)[number];

export interface TimelineEntry {
  timestamp?: string;
  event?: string;
  description?: string;
}

export interface Incident {
  id: string;
  title: string;
  severity: string;
  status: string;
  detection_source?: string | null;
  detected_at?: string | null;
  detection_id?: string | null;
  threat_type?: string | null;
  risk_score?: number | null;
  evidence?: Record<string, any> | null;
  timeline?: TimelineEntry[] | null;
  created_at: string;
  updated_at: string;
}

export interface IncidentListResponse {
  items: Incident[];
  total: number;
  page: number;
  page_size: number;
}

export interface SeverityCount {
  severity: string;
  count: number;
}

export interface StatusCount {
  status: string;
  count: number;
}

export interface ThreatTypeCount {
  threat_type: string;
  count: number;
}

export interface AlertStatistics {
  total_incidents: number;
  by_severity: SeverityCount[];
  by_status: StatusCount[];
  by_threat_type: ThreatTypeCount[];
}

export interface DetectRequest {
  index_type?: string;
  limit?: number;
}

export interface DetectResponse {
  logs_scanned: number;
  detections_found: number;
  incidents_created: number;
  incidents: Incident[];
}

export interface DetectionLatencyMetrics {
  average_ms?: number | null;
  last_ms?: number | null;
  total_detect_runs: number;
}

export interface Metrics {
  total_logs: number;
  total_detections: number;
  total_incidents: number;
  severity_distribution: SeverityCount[];
  detection_latency: DetectionLatencyMetrics;
  average_response_time_seconds?: number | null;
}