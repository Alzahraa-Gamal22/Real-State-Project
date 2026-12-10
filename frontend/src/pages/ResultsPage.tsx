import React, { useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  FileText,
  Info,
  MapPin,
  Printer,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, formatCompactEGP, formatEGP } from '../services/api';
import type { AnalysisResult } from '../types/api';
import { ErrorBanner, LoadingState, RecommendationBadge, RiskBadge, SectionHeader } from '../components/ui';
import {
  explainRiskForInvestor,
  formatPropertyTitle,
  getPropertyImage,
  normalizeVerdict,
  verdictDescription,
} from '../utils/propertyVisuals';

export function ResultsPage() {
  const { analysisId } = useParams<{ analysisId?: string }>();
  const routerLocation = useLocation();
  const stateAnalysis = (routerLocation.state as { analysis?: AnalysisResult } | null)?.analysis;

  const [data, setData] = useState<AnalysisResult | null>(stateAnalysis || null);
  const [loading, setLoading] = useState(!stateAnalysis);
  const [error, setError] = useState<string | null>(null);
  const [showMethodology, setShowMethodology] = useState(false);

  useEffect(() => {
    if (stateAnalysis && (!analysisId || stateAnalysis.analysis_id === analysisId)) {
      setData(stateAnalysis);
      setLoading(false);
      return;
    }

    if (analysisId) {
      setLoading(true);
      api
        .getAnalysisById(analysisId)
        .then(setData)
        .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load investment report'))
        .finally(() => setLoading(false));
    } else {
      setLoading(true);
      api
        .listAnalyses(1)
        .then((res) => {
          if (res.items.length > 0) {
            return api.getAnalysisById(res.items[0].analysis_id).then(setData);
          }
          setData(null);
        })
        .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load recent report'))
        .finally(() => setLoading(false));
    }
  }, [analysisId, stateAnalysis]);

  if (loading) return <LoadingState message="Preparing investment advisory report..." />;
  if (error) return <ErrorBanner title="Report Unavailable" message={error} />;

  if (!data) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-10 text-center shadow-sm">
        <TrendingUp className="mx-auto h-10 w-10 text-[#0D9488]" />
        <h1 className="mt-3 text-lg font-bold text-[#101B2D]">No Investment Report Selected</h1>
        <p className="mt-1 text-xs text-slate-500">
          Select a property in Explore Properties to generate a full valuation and investment recommendation report.
        </p>
        <Link
          to="/explore"
          className="mt-4 inline-flex items-center rounded-lg bg-[#101B2D] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#0D9488]"
        >
          Explore Properties
        </Link>
      </div>
    );
  }

  const prop = data.property_summary;
  const verdict = data.investment_verdict;
  const mkt = data.analytical_evidence.market_intelligence;
  const cmp = data.analytical_evidence.comparables_valuation;
  const fin = data.analytical_evidence.financial_returns;
  const rsk = data.analytical_evidence.risk_assessment;
  const audit = data.transparency_and_audit;

  const normalizedVerdict = normalizeVerdict(verdict.decision);
  const verdictMeta = verdictDescription(normalizedVerdict, Boolean(verdict.suggested_negotiation_target_egp));

  const handleDownloadJson = () => {
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${data.listing_id}_${data.analysis_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const pillars = [
    { key: 'valuation_attractiveness', label: 'Valuation Attractiveness' },
    { key: 'financial_return_quality', label: 'Financial Return Quality' },
    { key: 'market_fundamentals', label: 'Market Fundamentals' },
    { key: 'risk_and_legal_safety', label: 'Risk & Legal Safety' },
  ];

  const considerations = [
    ...(verdict.mitigation_steps || []),
    ...(audit.data_quality_warnings || []),
  ];

  return (
    <div className="space-y-6">
      {/* Property Header */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
        <div className="grid grid-cols-1 lg:grid-cols-12">
          <div className="relative h-56 lg:col-span-4 lg:h-auto bg-slate-200">
            <img
              src={getPropertyImage(prop.property_type)}
              alt={formatPropertyTitle(prop.property_type, prop.location, prop.city)}
              className="h-full w-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#101B2D]/80 via-transparent to-black/25" />
            <div className="absolute top-3 left-3">
              <span className="rounded bg-[#101B2D] px-2.5 py-1 text-xs font-bold text-white">
                {prop.listing_id}
              </span>
            </div>
            <div className="absolute bottom-3 left-3 right-3 text-white">
              <p className="text-[11px] uppercase tracking-wider text-slate-200">Asking Price</p>
              <p className="text-xl font-extrabold tabular-nums">{formatEGP(prop.asking_price_egp)}</p>
              <p className="text-xs text-teal-300 tabular-nums">{formatEGP(prop.asking_price_per_sqm_egp)} / m²</p>
            </div>
          </div>

          {/* Dedicated Investment Recommendation Summary (Section 3.E) */}
          <div className="p-6 lg:col-span-8">
            <div className="flex flex-col justify-between gap-4 border-b border-slate-100 pb-4 sm:flex-row sm:items-start">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <RecommendationBadge decision={verdict.decision} size="lg" />
                  <RiskBadge level={verdict.risk_level} />
                  <span className="text-xs font-medium text-slate-500">{verdictMeta.headline}</span>
                </div>
                <h1 className="mt-2.5 text-xl font-bold text-[#101B2D]">
                  {formatPropertyTitle(prop.property_type, prop.location, prop.city)}
                </h1>
                <p className="mt-1 flex items-center gap-1.5 text-xs text-slate-500">
                  <MapPin className="h-3.5 w-3.5 text-[#0D9488]" />
                  <span>
                    {prop.city ? `${prop.city} · ` : ''}
                    {prop.location} · {prop.area_sqm} m² · {prop.bedrooms} Beds · {prop.bathrooms} Baths · {prop.finishing_level || 'Unspecified'}
                  </span>
                </p>
              </div>

              <div className="no-print flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={handleDownloadJson}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-[#101B2D] hover:bg-slate-50"
                >
                  <Download className="h-3.5 w-3.5" />
                  JSON
                </button>
                <a
                  href={api.getMarkdownReportUrl(data.analysis_id)}
                  download={`${data.analysis_id}.md`}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-[#101B2D] hover:bg-slate-50"
                >
                  <FileText className="h-3.5 w-3.5" />
                  Markdown
                </a>
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#101B2D] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#0D9488]"
                >
                  <Printer className="h-3.5 w-3.5" />
                  Export PDF
                </button>
              </div>
            </div>

            {/* Key Investment Metrics Strip */}
            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-lg bg-[#F5F7FA] p-3 border border-slate-200/80">
                <p className="text-[10px] font-semibold uppercase text-slate-500">Investment Score</p>
                <p className="mt-0.5 text-base font-bold text-[#101B2D] tabular-nums">
                  {verdict.decision_score_0_100} / 100
                </p>
              </div>
              <div className="rounded-lg bg-teal-50/70 p-3 border border-teal-200/80">
                <p className="text-[10px] font-semibold uppercase text-teal-800">Expected Net Yield</p>
                <p className="mt-0.5 text-base font-bold text-teal-900 tabular-nums">
                  {fin ? `${fin.net_rental_yield_pct}%` : 'Unavailable'}
                </p>
              </div>
              <div className="rounded-lg bg-[#F5F7FA] p-3 border border-slate-200/80">
                <p className="text-[10px] font-semibold uppercase text-slate-500">Est. Annual Return</p>
                <p className="mt-0.5 text-base font-bold text-[#101B2D] tabular-nums">
                  {fin ? formatCompactEGP(fin.estimated_annual_cashflow_egp) : 'Unavailable'}
                </p>
              </div>
              <div className="rounded-lg bg-[#F5F7FA] p-3 border border-slate-200/80">
                <p className="text-[10px] font-semibold uppercase text-slate-500">Target Entry Price</p>
                <p className="mt-0.5 text-sm font-bold text-[#0D9488] tabular-nums">
                  {verdict.suggested_negotiation_target_egp
                    ? formatCompactEGP(verdict.suggested_negotiation_target_egp)
                    : normalizedVerdict === 'BUY'
                    ? formatCompactEGP(prop.asking_price_egp)
                    : 'Not advised'}
                </p>
              </div>
            </div>

            <div className="mt-4">
              <h2 className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                Investment Thesis & Rationale
              </h2>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-700">{verdict.executive_summary}</p>
            </div>
          </div>
        </div>
      </section>

      {/* Investment Pillars + Advantages / Risks / Considerations */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:col-span-3">
          <h2 className="text-sm font-bold text-[#101B2D]">Investment Scorecard</h2>
          <p className="mt-0.5 text-xs text-slate-500">Four-pillar property assessment</p>
          <div className="mt-4 space-y-4">
            {pillars.map((p) => {
              const score = verdict.detailed_reasoning?.pillar_scores?.[p.key];
              return (
                <div key={p.key}>
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-700">{p.label}</span>
                    <span className="font-bold text-[#101B2D] tabular-nums">
                      {score !== undefined ? `${score}/100` : 'Unavailable'}
                    </span>
                  </div>
                  <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-[#0D9488]"
                      style={{ width: `${Math.min(100, Math.max(4, score || 0))}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        <section className="rounded-xl border border-teal-200/80 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:col-span-3">
          <h2 className="flex items-center gap-2 text-sm font-bold text-teal-900">
            <CheckCircle2 className="h-4 w-4 text-[#0D9488]" />
            Main Investment Advantages
          </h2>
          <ul className="mt-3 space-y-2 text-xs text-slate-700">
            {verdict.key_positive_drivers.length === 0 ? (
              <li className="text-slate-400">No standout positive drivers identified.</li>
            ) : (
              verdict.key_positive_drivers.map((d, i) => (
                <li key={i} className="flex items-start gap-2 rounded-lg bg-teal-50/50 p-2.5 border border-teal-100">
                  <span className="font-bold text-[#0D9488]">+</span>
                  <span>{d}</span>
                </li>
              ))
            )}
          </ul>
        </section>

        <section className="rounded-xl border border-rose-200/80 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:col-span-3">
          <h2 className="flex items-center gap-2 text-sm font-bold text-rose-900">
            <ShieldAlert className="h-4 w-4 text-rose-600" />
            Potential Risks
          </h2>
          <ul className="mt-3 space-y-2 text-xs text-slate-700">
            {verdict.key_risk_drivers.length === 0 ? (
              <li className="text-slate-400">No major risk flags raised.</li>
            ) : (
              verdict.key_risk_drivers.map((r, i) => (
                <li key={i} className="flex items-start gap-2 rounded-lg bg-rose-50/50 p-2.5 border border-rose-100">
                  <span className="font-bold text-rose-600">!</span>
                  <span>{r}</span>
                </li>
              ))
            )}
          </ul>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:col-span-3">
          <h2 className="flex items-center gap-2 text-sm font-bold text-[#101B2D]">
            <AlertCircle className="h-4 w-4 text-[#C5A46D]" />
            Important Considerations
          </h2>
          <ul className="mt-3 space-y-2 text-xs text-slate-600">
            {considerations.length === 0 ? (
              <li className="text-slate-400">Standard legal & inspection checks apply.</li>
            ) : (
              considerations.slice(0, 5).map((c, i) => (
                <li key={i} className="rounded-lg bg-[#F5F7FA] p-2.5 border border-slate-200/70">
                  {c}
                </li>
              ))
            )}
          </ul>
        </section>
      </div>

      {/* Valuation Comparables + Financial Scenarios */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
          <SectionHeader
            title="Market Valuation & Comparable Properties"
            subtitle={cmp ? `Fair market value derived from ${cmp.matched_comps_count} similar listings` : 'Unavailable'}
            action={
              cmp?.valuation_signal ? (
                <span className="rounded bg-[#101B2D] px-2.5 py-1 text-[10px] font-bold uppercase text-white">
                  {cmp.valuation_signal}
                </span>
              ) : undefined
            }
          />

          {cmp ? (
            <>
              <div className="mt-4 grid grid-cols-3 gap-3 rounded-lg bg-[#F5F7FA] p-3 text-center border border-slate-200/80">
                <div>
                  <p className="text-[10px] font-semibold uppercase text-slate-500">Est. Fair Value</p>
                  <p className="mt-0.5 text-sm font-bold text-[#101B2D] tabular-nums">
                    {formatEGP(cmp.estimated_fair_market_value_egp)}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-semibold uppercase text-slate-500">Benchmark / m²</p>
                  <p className="mt-0.5 text-sm font-bold text-[#0D9488] tabular-nums">
                    {formatEGP(cmp.comp_avg_price_per_sqm_egp)}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-semibold uppercase text-slate-500">Price Variance</p>
                  <p
                    className={`mt-0.5 text-sm font-bold tabular-nums ${
                      cmp.price_discrepancy_pct <= 0 ? 'text-[#0D9488]' : 'text-rose-600'
                    }`}
                  >
                    {cmp.price_discrepancy_pct > 0 ? `+${cmp.price_discrepancy_pct}%` : `${cmp.price_discrepancy_pct}%`}
                  </p>
                </div>
              </div>
              {cmp.explanation && <p className="mt-3 text-xs text-slate-600">{cmp.explanation}</p>}

              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-[11px] text-slate-500">
                      <th className="py-2 pr-2">Listing</th>
                      <th className="py-2 pr-2">Location</th>
                      <th className="py-2 pr-2">Area</th>
                      <th className="py-2 pr-2">Price / m²</th>
                      <th className="py-2 text-right">Similarity</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {cmp.comparables_summary.slice(0, 6).map((c) => (
                      <tr key={c.comp_id}>
                        <td className="py-2 pr-2 font-semibold text-[#101B2D]">{c.comp_id}</td>
                        <td className="py-2 pr-2 text-slate-600">{c.location || c.city || 'Egypt'}</td>
                        <td className="py-2 pr-2 tabular-nums">{c.area_sqm} m²</td>
                        <td className="py-2 pr-2 font-medium tabular-nums">{Math.round(c.price_per_sqm).toLocaleString()}</td>
                        <td className="py-2 text-right font-semibold text-[#0D9488] tabular-nums">
                          {Math.round(c.similarity_score * 100)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <p className="mt-4 text-xs text-slate-500">Comparable market properties are unavailable for this listing.</p>
          )}
        </section>

        {/* Financial Projections */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
          <SectionHeader
            title="Financial Projections & Sensitivity Scenarios"
            subtitle="Projected rental income, operating income (NOI), and cash flow under 3 vacancy cases"
          />

          {fin ? (
            <>
              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-lg bg-[#F5F7FA] p-2.5 border border-slate-200/80">
                  <p className="text-[10px] font-semibold uppercase text-slate-500">Est. Monthly Rent</p>
                  <p className="mt-0.5 text-xs font-bold text-[#101B2D] tabular-nums">
                    {formatEGP(fin.estimated_monthly_rent_egp)}
                  </p>
                </div>
                <div className="rounded-lg bg-[#F5F7FA] p-2.5 border border-slate-200/80">
                  <p className="text-[10px] font-semibold uppercase text-slate-500">Cap Rate / CoC ROI</p>
                  <p className="mt-0.5 text-xs font-bold text-[#0D9488] tabular-nums">
                    {fin.cap_rate_pct}% / {fin.cash_on_cash_roi_pct ?? '—'}%
                  </p>
                </div>
                <div className="rounded-lg bg-[#F5F7FA] p-2.5 border border-slate-200/80">
                  <p className="text-[10px] font-semibold uppercase text-slate-500">Operating Expenses</p>
                  <p className="mt-0.5 text-xs font-bold text-[#101B2D] tabular-nums">
                    {formatCompactEGP(fin.annual_operating_expenses_egp)}/yr
                  </p>
                </div>
                <div className="rounded-lg bg-[#F5F7FA] p-2.5 border border-slate-200/80">
                  <p className="text-[10px] font-semibold uppercase text-slate-500">5Y Levered IRR</p>
                  <p className="mt-0.5 text-xs font-bold text-[#101B2D] tabular-nums">
                    {fin.irr_5y_levered_pct !== null && fin.irr_5y_levered_pct !== undefined
                      ? `${fin.irr_5y_levered_pct}%`
                      : 'Unavailable'}
                  </p>
                </div>
              </div>

              <div className="mt-4 h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={fin.scenario_analysis} margin={{ top: 8, right: 10, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `${Math.round(v / 1000)}K`} />
                    <Tooltip formatter={(val: unknown) => formatEGP(Number(val))} />
                    <Bar dataKey="noi_egp" name="Net Operating Income" fill="#101B2D" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="annual_cash_flow_after_debt_egp" name="Annual Cash Flow" fill="#0D9488" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </>
          ) : (
            <p className="mt-4 text-xs text-slate-500">Financial projections are unavailable for this property.</p>
          )}
        </section>
      </div>

      {/* Market Context & Risk Overview */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
          <SectionHeader
            title="Local Market Context"
            subtitle={mkt ? `${mkt.market_segment} · ${mkt.area_demand_level} Demand` : 'Unavailable'}
          />
          {mkt ? (
            <>
              <div className="mt-3 grid grid-cols-3 gap-3 text-xs">
                <div className="rounded-lg bg-[#F5F7FA] p-2.5 border border-slate-200/80">
                  <span className="text-[10px] uppercase text-slate-500">Area Avg / m²</span>
                  <p className="mt-0.5 font-bold text-[#101B2D] tabular-nums">{formatEGP(mkt.avg_price_per_sqm_egp)}</p>
                </div>
                <div className="rounded-lg bg-[#F5F7FA] p-2.5 border border-slate-200/80">
                  <span className="text-[10px] uppercase text-slate-500">12M Growth</span>
                  <p className="mt-0.5 font-bold text-[#0D9488] tabular-nums">
                    +{mkt.price_growth_12m_pct ?? mkt.quarterly_growth_rate_pct * 4}%
                  </p>
                </div>
                <div className="rounded-lg bg-[#F5F7FA] p-2.5 border border-slate-200/80">
                  <span className="text-[10px] uppercase text-slate-500">Market Trend</span>
                  <p className="mt-0.5 font-bold text-[#101B2D]">{mkt.market_trend}</p>
                </div>
              </div>
              {mkt.notes && <p className="mt-3 text-xs text-slate-600">{mkt.notes}</p>}
              {mkt.monthly_trend_series.length > 0 && (
                <div className="mt-4 h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={mkt.monthly_trend_series}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `${Math.round(v / 1000)}K`} />
                      <Tooltip formatter={(val: unknown) => `${Number(val).toLocaleString()} EGP/m²`} />
                      <Line type="monotone" dataKey="avg_price_per_sqm_egp" stroke="#0D9488" strokeWidth={2.5} dot={{ r: 2.5 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </>
          ) : (
            <p className="mt-4 text-xs text-slate-500">Market trend data is unavailable.</p>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
          <SectionHeader
            title="Investment Risk Snapshot"
            subtitle={rsk ? `Overall Risk: ${rsk.overall_risk_score}/10 (${rsk.risk_level})` : 'Unavailable'}
            action={
              <Link to={`/risk?id=${data.analysis_id}`} className="text-xs font-semibold text-[#0D9488] hover:underline">
                Full 9-Category Risk Report →
              </Link>
            }
          />
          {rsk ? (
            <div className="mt-4 space-y-3">
              <p className="rounded-lg bg-[#F5F7FA] p-3 text-xs leading-relaxed text-slate-700 border border-slate-200/80">
                {explainRiskForInvestor(rsk.overall_risk_score, rsk.risk_level)}
              </p>
              <div className="grid grid-cols-2 gap-2.5 text-xs">
                <div className="rounded-lg border border-slate-200/70 p-2.5">
                  <span className="text-[10px] uppercase text-slate-400">Legal Status</span>
                  <p className="mt-0.5 font-semibold text-[#101B2D]">{rsk.legal_risk_status}</p>
                </div>
                <div className="rounded-lg border border-slate-200/70 p-2.5">
                  <span className="text-[10px] uppercase text-slate-400">Exit Liquidity</span>
                  <p className="mt-0.5 font-semibold text-[#101B2D]">{rsk.liquidity_risk}</p>
                </div>
              </div>
            </div>
          ) : (
            <p className="mt-4 text-xs text-slate-500">Risk assessment is unavailable.</p>
          )}
        </section>
      </div>

      {/* Section 3.F: Optional Data & Methodology Transparency */}
      <section className="rounded-xl border border-slate-200 bg-white shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
        <button
          type="button"
          onClick={() => setShowMethodology(!showMethodology)}
          className="flex w-full items-center justify-between px-5 py-4 text-left"
        >
          <div className="flex items-center gap-2">
            <Info className="h-4 w-4 text-[#0D9488]" />
            <span className="text-xs font-bold uppercase tracking-wider text-[#101B2D]">
              Data & Methodology
            </span>
          </div>
          {showMethodology ? <ChevronUp className="h-4 w-4 text-slate-500" /> : <ChevronDown className="h-4 w-4 text-slate-500" />}
        </button>

        {showMethodology && (
          <div className="border-t border-slate-100 px-5 py-4 text-xs text-slate-600 grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <p>
                <strong className="text-[#101B2D]">Data Sources:</strong> Aggregated Egyptian residential asking-price listings, regional market indices (2022–2026), and district yield benchmarks.
              </p>
              <p>
                <strong className="text-[#101B2D]">Last Report Update:</strong>{' '}
                {audit.timestamp_utc ? new Date(audit.timestamp_utc).toLocaleString() : 'Current session'}
              </p>
              <p>
                <strong className="text-[#101B2D]">Analysis Methodology:</strong> Comparable sales similarity weighting, discounted cashflow and vacancy stress-testing, and nine-factor risk scoring.
              </p>
            </div>
            <div className="space-y-2">
              <p>
                <strong className="text-[#101B2D]">Reliability Indicator:</strong>{' '}
                {Math.round(verdict.confidence_score * 100)}% confidence based on comparable market coverage and district completeness.
              </p>
              <p>
                <strong className="text-[#101B2D]">Important Note:</strong> Publicly observed asking prices are not verified closed transaction deeds; confirm title registration and contractual terms before closing.
              </p>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
