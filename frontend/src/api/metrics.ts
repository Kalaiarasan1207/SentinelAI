import { apiClient } from "@/api/client";
import type { Metrics } from "@/types";

export async function getMetrics(): Promise<Metrics> {
  const { data } = await apiClient.get<Metrics>("/metrics");
  return data;
}