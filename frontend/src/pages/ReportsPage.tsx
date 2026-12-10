import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, ExternalLink, FileCode2, FileText, Search } from 'lucide-react';
import { api, formatEGP } from '../services/api';
import type { RecentAnalysisSummary } from '../types/api';
import { ErrorBanner, LoadingState, RecommendationBadge, RiskBadge } from '../components/ui';
import { formatPropertyTitle } from '../utils/propertyVisuals';

export function ReportsPage() {
  const [items, setItems] = useState<RecentAnalysisSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState('');
  const [exportingId, setExportingId] = useState<string | null>(null);

  useEffect(() => {
    api
      .listAnalyses(100)
      .then((res) => setItems(res.items || []))
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load investment reports'))
      .finally(() => setLoading(false));
  }, []);

  const handleExportJson = async (analysisId: string, listingId: string) => {
    try {
      setExportingId(analysisId);
      const full = await api.getAnalysisById(analysisId);
      const blob = new Blob([JSON.stringify(full, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${listingId}_${analysisId}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setExportingId(null);
    }
  };

  const filtered = items.filter((item) => {
    const q = filter.trim().toLowerCase();
    if (!q) return true;
    return (
      item.listing_id.toLowerCase().includes(q) ||
      item.analysis_id.toLowerCase().includes(q) ||
      (item.city || '').toLowerCase().includes(q) ||
      item.location.toLowerCase().includes(q) ||
      item.decision.toLowerCase().includes(q)
    );
  });

  if (loading) return <LoadingState message="Loading saved investment reports..." />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-5">
      <section className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[#101B2D]">Investment Reports</h1>
          <p className="mt-1 text-xs text-slate-500">
            Access previously generated property evaluations, review recommendations, and export reports to JSON, Markdown, or PDF.
          </p>
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="search"
            aria-label="Filter saved reports"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Search property, city, or verdict..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs focus:border-[#0D9488] focus:outline-none"
          />
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
        {filtered.length === 0 ? (
          <div className="p-12 text-center">
            <FileText className="mx-auto h-10 w-10 text-slate-300" />
            <h2 className="mt-3 text-sm font-bold text-[#101B2D]">No Saved Investment Reports</h2>
            <p className="mt-1 text-xs text-slate-500">Evaluate a property from Explore Properties to generate your first report.</p>
            <Link
              to="/explore"
              className="mt-4 inline-flex items-center rounded-lg bg-[#101B2D] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0D9488]"
            >
              Explore Properties
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-[#F5F7FA] text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="px-4 py-3">Analysis Date</th>
                  <th className="px-4 py-3">Property Name & Location</th>
                  <th className="px-4 py-3">Asking Price</th>
                  <th className="px-4 py-3">Recommendation</th>
                  <th className="px-4 py-3">Risk Level</th>
                  <th className="px-4 py-3">Score</th>
                  <th className="px-4 py-3 text-right">Actions & Export</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((item) => (
                  <tr key={item.analysis_id} className="hover:bg-slate-50/80">
                    <td className="px-4 py-3 text-slate-500 tabular-nums">
                      {item.created_at ? new Date(item.created_at).toLocaleDateString() : '—'}
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-bold text-[#101B2D]">
                        {formatPropertyTitle(item.property_type, item.location, item.city)}
                      </div>
                      <div className="text-[11px] text-slate-400">{item.listing_id}</div>
                    </td>
                    <td className="px-4 py-3 font-semibold text-[#101B2D] tabular-nums">
                      {formatEGP(item.asking_price_egp)}
                    </td>
                    <td className="px-4 py-3">
                      <RecommendationBadge decision={item.decision} size="sm" />
                    </td>
                    <td className="px-4 py-3">
                      <RiskBadge level={item.risk_level} />
                    </td>
                    <td className="px-4 py-3 font-bold text-[#0D9488] tabular-nums">
                      {item.decision_score}/100
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Link
                          to={`/report/${item.analysis_id}`}
                          className="inline-flex items-center gap-1 rounded-md bg-[#101B2D] px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-[#0D9488]"
                        >
                          <ExternalLink className="h-3 w-3" />
                          View Report
                        </Link>
                        <button
                          type="button"
                          disabled={exportingId === item.analysis_id}
                          onClick={() => handleExportJson(item.analysis_id, item.listing_id)}
                          className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-2.5 py-1.5 text-[11px] font-semibold text-[#101B2D] hover:bg-slate-50 disabled:opacity-50"
                        >
                          <FileCode2 className="h-3 w-3" />
                          JSON
                        </button>
                        <a
                          href={api.getMarkdownReportUrl(item.analysis_id)}
                          download={`${item.analysis_id}.md`}
                          className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-2.5 py-1.5 text-[11px] font-semibold text-[#101B2D] hover:bg-slate-50"
                        >
                          <Download className="h-3 w-3" />
                          .md
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
