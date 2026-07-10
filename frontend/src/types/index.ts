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
