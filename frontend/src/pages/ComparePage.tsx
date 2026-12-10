import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  ArrowRight,
  GitCompareArrows,
  MapPin,
  Plus,
  Trash2,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, formatCompactEGP, formatEGP } from '../services/api';
import type { AnalysisResult, RecentAnalysisSummary } from '../types/api';
import { ErrorBanner, LoadingState, RecommendationBadge, RiskBadge, SectionHeader } from '../components/ui';
import { formatPropertyTitle, getPropertyImage } from '../utils/propertyVisuals';

export function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [allSummaries, setAllSummaries] = useState<RecentAnalysisSummary[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [loadedReports, setLoadedReports] = useState<AnalysisResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [addChoice, setAddChoice] = useState('');

  useEffect(() => {
    const paramIds = (searchParams.get('ids') || '')
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    api
      .listAnalyses(100)
      .then((res) => {
        const items = res.items || [];
        setAllSummaries(items);
        if (paramIds.length > 0) {
          setSelectedIds(paramIds.slice(0, 4));
        } else {
          setSelectedIds(items.slice(0, 3).map((x) => x.analysis_id));
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load evaluated properties'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedIds.length === 0) {
      setLoadedReports([]);
      return;
    }
    Promise.all(selectedIds.map((id) => api.getAnalysisById(id).catch(() => null)))
      .then((results) => {
        setLoadedReports(results.filter((r): r is AnalysisResult => r !== null));
      });
  }, [selectedIds]);

  const handleAddProperty = () => {
    if (!addChoice || selectedIds.includes(addChoice) || selectedIds.length >= 4) return;
    const next = [...selectedIds, addChoice];
    setSelectedIds(next);
    setSearchParams({ ids: next.join(',') });
    setAddChoice('');
  };

  const handleRemove = (id: string) => {
    const next = selectedIds.filter((x) => x !== id);
    setSelectedIds(next);
    if (next.length > 0) setSearchParams({ ids: next.join(',') });
    else setSearchParams({});
  };

  if (loading) return <LoadingState message="Loading properties for side-by-side comparison..." />;
  if (error) return <ErrorBanner message={error} />;

  const availableToAdd = allSummaries.filter((s) => !selectedIds.includes(s.analysis_id));

  const chartData = loadedReports.map((r) => ({
    name: r.listing_id,
    score: r.investment_verdict.decision_score_0_100,
    netYield: r.analytical_evidence.financial_returns?.net_rental_yield_pct ?? 0,
    roi: r.analytical_evidence.financial_returns?.cash_on_cash_roi_pct ?? 0,
  }));

  return (
    <div className="space-y-6">
      {/* Header + Selector */}
      <section className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:flex-row lg:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[#101B2D]">Compare Investments</h1>
          <p className="mt-1 text-xs text-slate-500">
            Evaluate up to 4 analyzed Egyptian properties side-by-side on price, rental yield, expected ROI, risk, and verdict.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {availableToAdd.length > 0 && selectedIds.length < 4 && (
            <>
              <select
                aria-label="Select evaluated property to compare"
                value={addChoice}
                onChange={(e) => setAddChoice(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-[#101B2D]"
              >
                <option value="">Add evaluated property...</option>
                {availableToAdd.map((s) => (
                  <option key={s.analysis_id} value={s.analysis_id}>
                    {s.listing_id} — {s.city || s.location} ({s.decision_score}/100)
                  </option>
                ))}
              </select>
              <button
                type="button"
                disabled={!addChoice}
                onClick={handleAddProperty}
                className="inline-flex items-center gap-1 rounded-lg bg-[#0D9488] px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-40"
              >
                <Plus className="h-3.5 w-3.5" />
                Add
              </button>
            </>
          )}
          <Link
            to="/explore"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-[#101B2D] hover:bg-slate-50"
          >
            Explore More Properties
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </section>

      {loadedReports.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <GitCompareArrows className="mx-auto h-10 w-10 text-slate-300" />
          <h2 className="mt-3 text-base font-bold text-[#101B2D]">No Properties Selected for Comparison</h2>
          <p className="mt-1 text-xs text-slate-500">
            Evaluate properties in Explore Properties or select from your existing reports to compare them side by side.
          </p>
          <Link
            to="/explore"
            className="mt-4 inline-flex items-center rounded-lg bg-[#101B2D] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0D9488]"
          >
            Browse Properties
          </Link>
        </div>
      ) : (
        <>
          {/* Side-by-Side Comparison Cards */}
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-4">
            {loadedReports.map((r) => {
              const p = r.property_summary;
              const v = r.investment_verdict;
              const fin = r.analytical_evidence.financial_returns;
              const rsk = r.analytical_evidence.risk_assessment;

              return (
                <article
                  key={r.analysis_id}
                  className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-[0_1px_2px_rgba(16,27,45,0.04)]"
                >
                  <div className="relative h-40 w-full bg-slate-200">
                    <img
                      src={getPropertyImage(p.property_type)}
                      alt={formatPropertyTitle(p.property_type, p.location, p.city)}
                      className="h-full w-full object-cover"
                    />
                    <button
                      type="button"
                      onClick={() => handleRemove(r.analysis_id)}
                      className="absolute top-2.5 right-2.5 rounded-md bg-black/60 p-1.5 text-white hover:bg-rose-600"
                      title="Remove from comparison"
                      aria-label={`Remove ${p.listing_id} from comparison`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                    <div className="absolute bottom-2.5 left-2.5 flex items-center gap-1.5">
                      <span className="rounded bg-[#101B2D] px-2 py-0.5 text-[10px] font-bold text-white">
                        {p.listing_id}
                      </span>
                      <RecommendationBadge decision={v.decision} size="sm" />
                    </div>
                  </div>

                  <div className="flex flex-1 flex-col p-4 space-y-3">
                    <div>
                      <h3 className="line-clamp-1 text-sm font-bold text-[#101B2D]">
                        {formatPropertyTitle(p.property_type, p.location, p.city)}
                      </h3>
                      <p className="mt-0.5 flex items-center gap-1 truncate text-xs text-slate-500">
                        <MapPin className="h-3 w-3 text-[#0D9488] shrink-0" />
                        <span>{p.city || p.location}</span>
                      </p>
                    </div>

                    <div className="grid grid-cols-2 gap-2 rounded-lg bg-[#F5F7FA] p-2.5 text-xs border border-slate-200/70">
                      <div>
                        <span className="text-[10px] text-slate-400">Total Price</span>
                        <p className="font-bold text-[#101B2D] tabular-nums">{formatCompactEGP(p.asking_price_egp)}</p>
                      </div>
                      <div>
                        <span className="text-[10px] text-slate-400">Price / m²</span>
                        <p className="font-bold text-[#0D9488] tabular-nums">
                          {Math.round(p.asking_price_per_sqm_egp).toLocaleString()} EGP
                        </p>
                      </div>
                      <div>
                        <span className="text-[10px] text-slate-400">Area / Type</span>
                        <p className="font-semibold text-slate-700 tabular-nums">
                          {p.area_sqm} m² · {p.property_type}
                        </p>
                      </div>
                      <div>
                        <span className="text-[10px] text-slate-400">Investment Score</span>
                        <p className="font-bold text-[#101B2D] tabular-nums">{v.decision_score_0_100}/100</p>
                      </div>
                    </div>

                    <dl className="space-y-1.5 text-xs">
                      <div className="flex justify-between">
                        <dt className="text-slate-500">Expected Rental Yield</dt>
                        <dd className="font-bold text-[#0D9488] tabular-nums">
                          {fin ? `${fin.net_rental_yield_pct}%` : 'Unavailable'}
                        </dd>
                      </div>
                      <div className="flex justify-between">
                        <dt className="text-slate-500">Expected ROI</dt>
                        <dd className="font-bold text-[#101B2D] tabular-nums">
                          {fin && fin.cash_on_cash_roi_pct !== null && fin.cash_on_cash_roi_pct !== undefined
                            ? `${fin.cash_on_cash_roi_pct}%`
                            : 'Unavailable'}
                        </dd>
                      </div>
                      <div className="flex justify-between items-center">
                        <dt className="text-slate-500">Risk Level</dt>
                        <dd>
                          <RiskBadge level={rsk?.risk_level || v.risk_level} />
                        </dd>
                      </div>
                    </dl>

                    <Link
                      to={`/report/${r.analysis_id}`}
                      className="mt-auto block rounded-lg border border-slate-300 py-2 text-center text-xs font-semibold text-[#101B2D] transition hover:bg-[#101B2D] hover:text-white"
                    >
                      Open Full Report
                    </Link>
                  </div>
                </article>
              );
            })}
          </div>

          {/* Side-by-Side Comparison Chart & Matrix */}
          <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-5">
              <SectionHeader
                title="Score & Return Comparison"
                subtitle="Investment score vs. net rental yield and ROI (%)"
              />
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 10, right: 12, left: 0, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="score" name="Investment Score" fill="#101B2D" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="netYield" name="Net Yield (%)" fill="#0D9488" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="roi" name="Expected ROI (%)" fill="#C5A46D" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-7">
              <SectionHeader
                title="Side-by-Side Financial & Risk Matrix"
                subtitle="Direct metric comparison across selected properties"
              />
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase text-slate-500">
                      <th className="py-2 pr-3">Metric</th>
                      {loadedReports.map((r) => (
                        <th key={r.analysis_id} className="py-2 px-2 text-[#101B2D]">
                          {r.listing_id}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 tabular-nums">
                    <tr>
                      <td className="py-2.5 pr-3 font-medium text-slate-600">Total Price</td>
                      {loadedReports.map((r) => (
                        <td key={r.analysis_id} className="py-2.5 px-2 font-semibold">
                          {formatEGP(r.property_summary.asking_price_egp)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="py-2.5 pr-3 font-medium text-slate-600">Estimated Fair Value</td>
                      {loadedReports.map((r) => (
                        <td key={r.analysis_id} className="py-2.5 px-2">
                          {formatEGP(r.analytical_evidence.comparables_valuation?.estimated_fair_market_value_egp)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="py-2.5 pr-3 font-medium text-slate-600">Est. Monthly Rent</td>
                      {loadedReports.map((r) => (
                        <td key={r.analysis_id} className="py-2.5 px-2">
                          {formatEGP(r.analytical_evidence.financial_returns?.estimated_monthly_rent_egp)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="py-2.5 pr-3 font-medium text-slate-600">Annual Cash Flow</td>
                      {loadedReports.map((r) => (
                        <td key={r.analysis_id} className="py-2.5 px-2 font-semibold text-[#0D9488]">
                          {formatEGP(r.analytical_evidence.financial_returns?.estimated_annual_cashflow_egp)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="py-2.5 pr-3 font-medium text-slate-600">Overall Risk Score</td>
                      {loadedReports.map((r) => (
                        <td key={r.analysis_id} className="py-2.5 px-2">
                          {r.analytical_evidence.risk_assessment
                            ? `${r.analytical_evidence.risk_assessment.overall_risk_score}/10 (${r.analytical_evidence.risk_assessment.risk_level})`
                            : 'Unavailable'}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="py-2.5 pr-3 font-medium text-slate-600">Recommendation</td>
                      {loadedReports.map((r) => (
                        <td key={r.analysis_id} className="py-2.5 px-2">
                          <RecommendationBadge decision={r.investment_verdict.decision} size="sm" />
                        </td>
                      ))}
                    </tr>
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
