import type {
  AnalysisResult,
  AnalyzeRequestPayload,
  DashboardSummary,
  DataQualityReport,
  PropertyRecord,
  RecentAnalysisSummary,
} from '../types/api';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail);
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () =>
    request<{ status: string; app_name: string; version: string; dataset_records: number; real_records: number; synthetic_records: number }>('/health'),

  getDashboardSummary: () => request<DashboardSummary>('/api/dashboard/summary'),

  getDataQuality: () => request<DataQualityReport>('/api/data-quality'),

  getProperties: (params: {
    page?: number;
    page_size?: number;
    city?: string;
    property_type?: string;
    origin?: string;
    search?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params.page) qs.set('page', String(params.page));
    if (params.page_size) qs.set('page_size', String(params.page_size));
    if (params.city && params.city !== 'All') qs.set('city', params.city);
    if (params.property_type && params.property_type !== 'All') qs.set('property_type', params.property_type);
    if (params.origin && params.origin !== 'all') qs.set('origin', params.origin);
    if (params.search) qs.set('search', params.search);
    return request<{ total: number; page: number; page_size: number; items: PropertyRecord[] }>(
      `/api/properties?${qs.toString()}`
    );
  },

  getPropertyDetail: (propertyId: string) => request<PropertyRecord>(`/api/properties/${encodeURIComponent(propertyId)}`),

  analyzeProperty: (payload: AnalyzeRequestPayload) =>
    request<AnalysisResult>('/api/analyze', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getAnalysisById: (analysisId: string) => request<AnalysisResult>(`/api/analysis/${encodeURIComponent(analysisId)}`),

  listAnalyses: (limit = 100) => request<{ items: RecentAnalysisSummary[] }>(`/api/analyses?limit=${limit}`),

  getMarkdownReportUrl: (analysisId: string) => `${API_BASE}/api/reports/${encodeURIComponent(analysisId)}/markdown`,
};

export function formatEGP(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return 'Unavailable';
  return `${Math.round(value).toLocaleString('en-US')} EGP`;
}

export function formatCompactEGP(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return 'Unavailable';
  if (Math.abs(value) >= 1_000_000) return `${(value / 1_000_000).toFixed(2)}M EGP`;
  if (Math.abs(value) >= 1_000) return `${(value / 1_000).toFixed(0)}K EGP`;
  return `${Math.round(value)} EGP`;
}
