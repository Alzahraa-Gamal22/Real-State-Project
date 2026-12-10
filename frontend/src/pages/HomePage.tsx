import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Award,
  Building2,
  DollarSign,
  GitCompareArrows,
  Percent,
  Play,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, formatCompactEGP, formatEGP } from '../services/api';
import type { DashboardSummary, RecentAnalysisSummary } from '../types/api';
import { ErrorBanner, KpiCard, LoadingState, RecommendationBadge, RiskBadge, SectionHeader } from '../components/ui';
import { formatPropertyTitle, getPropertyImage, normalizeVerdict } from '../utils/propertyVisuals';

export function HomePage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [allAnalyses, setAllAnalyses] = useState<RecentAnalysisSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [runningId, setRunningId] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([api.getDashboardSummary(), api.listAnalyses(100)])
      .then(([sum, anl]) => {
        setSummary(sum);
        setAllAnalyses(anl.items || []);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to reach platform services.'))
      .finally(() => setLoading(false));
  }, []);

  const handleEvaluate = async (listingId: string) => {
    try {
      setRunningId(listingId);
      const res = await api.analyzeProperty({ listing_id: listingId });
      navigate(`/report/${res.analysis_id}`, { state: { analysis: res } });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Evaluation failed');
    } finally {
      setRunningId(null);
    }
  };

  if (loading) return <LoadingState message="Loading Egyptian real estate investment overview..." />;
  if (error || !summary) return <ErrorBanner title="Service Unavailable" message={error || 'Dashboard summary unavailable.'} />;

  // Derive real KPIs strictly from backend data
  const roiValues = allAnalyses
    .map((a) => a.roi_pct ?? a.net_rental_yield_pct)
    .filter((v): v is number => v !== null && v !== undefined && !Number.isNaN(v));
  const avgExpectedRoi =
    roiValues.length > 0
      ? `${(roiValues.reduce((acc, v) => acc + v, 0) / roiValues.length).toFixed(2)}%`
      : 'Unavailable';

  const annualReturnsEgp = allAnalyses
    .filter((a) => a.net_rental_yield_pct !== null && a.net_rental_yield_pct !== undefined && a.asking_price_egp > 0)
    .map((a) => (a.asking_price_egp * (a.net_rental_yield_pct as number)) / 100);
  const avgAnnualReturn =
    annualReturnsEgp.length > 0
      ? formatCompactEGP(annualReturnsEgp.reduce((acc, v) => acc + v, 0) / annualReturnsEgp.length)
      : 'Unavailable';

  const riskDist = summary.analyses_telemetry.risk_distribution || {};
  const dominantRisk =
    summary.analyses_telemetry.total_analyses_run === 0
      ? 'Unavailable'
      : Object.entries(riskDist).sort((a, b) => b[1] - a[1])[0]?.[0] || 'Medium';

  // Best opportunity: highest-scoring analyzed BUY/HOLD, else top screened opportunity
  const bestAnalyzed = [...allAnalyses].sort((a, b) => b.decision_score - a.decision_score)[0];
  const topScreened = summary.investment_opportunities[0];
  const bestOpportunityLabel = bestAnalyzed
    ? bestAnalyzed.listing_id
    : topScreened
    ? topScreened.property_id
    : 'Unavailable';
  const bestOpportunitySub = bestAnalyzed
    ? `${bestAnalyzed.city || bestAnalyzed.location} · Score ${bestAnalyzed.decision_score}/100`
    : topScreened
    ? `${topScreened.city} · ${topScreened.cap_rate_pct ? `Cap ${topScreened.cap_rate_pct}%` : `${topScreened.discount_vs_city_pct}% vs median`}`
    : 'Evaluate listings to identify';

  const topCities = summary.city_statistics.slice(0, 7);

  return (
    <div className="space-y-6">
      {/* Executive Header */}
      <section className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:flex-row lg:items-center">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-[#0D9488]">
            Egypt Real Estate Investment Terminal
          </p>
          <h1 className="mt-1 text-xl font-bold tracking-tight text-[#101B2D] sm:text-2xl">
            Investment Overview
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Covering {summary.dataset_counts.total.toLocaleString()} properties across {summary.cities_covered} Egyptian cities · Median price{' '}
            {Math.round(summary.median_price_per_sqm_egp).toLocaleString()} EGP/m²
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/explore"
            className="inline-flex items-center gap-2 rounded-lg bg-[#101B2D] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-[#0D9488]"
          >
            Explore Properties
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
          <Link
            to="/compare"
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-[#101B2D] transition hover:bg-slate-50"
          >
            <GitCompareArrows className="h-3.5 w-3.5 text-[#0D9488]" />
            Compare Investments
          </Link>
        </div>
      </section>

      {/* Top 6 Investment KPIs */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <KpiCard
          title="Properties Analyzed"
          value={summary.analyses_telemetry.total_analyses_run.toLocaleString()}
          subtitle={`of ${summary.dataset_counts.total.toLocaleString()} tracked`}
          icon={<Activity className="h-4 w-4" />}
          tone="navy"
        />
        <KpiCard
          title="Average Property Price"
          value={formatCompactEGP(summary.avg_asking_price_egp)}
          subtitle={`Median: ${formatCompactEGP(summary.median_asking_price_egp)}`}
          icon={<Building2 className="h-4 w-4" />}
          tone="slate"
        />
        <KpiCard
          title="Expected ROI"
          value={avgExpectedRoi}
          subtitle={roiValues.length > 0 ? `${roiValues.length} evaluated properties` : 'Evaluate a property'}
          icon={<Percent className="h-4 w-4" />}
          tone="teal"
        />
        <KpiCard
          title="Est. Annual Return"
          value={avgAnnualReturn}
          subtitle={annualReturnsEgp.length > 0 ? 'Avg projected net income' : 'Evaluate a property'}
          icon={<DollarSign className="h-4 w-4" />}
          tone="teal"
        />
        <KpiCard
          title="Overall Inv. Risk"
          value={dominantRisk}
          subtitle={
            summary.analyses_telemetry.total_analyses_run > 0
              ? `High Risk: ${(riskDist.High || 0) + (riskDist.Critical || 0)}`
              : 'Pending evaluation'
          }
          icon={<ShieldAlert className="h-4 w-4" />}
          tone={dominantRisk === 'High' ? 'rose' : 'gold'}
        />
        <KpiCard
          title="Best Opportunity"
          value={bestOpportunityLabel}
          subtitle={bestOpportunitySub}
          icon={<Award className="h-4 w-4" />}
          tone="gold"
        />
      </section>

      {/* Market Overview Charts */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
          <SectionHeader
            title="Median Asking Price by City (EGP / m²)"
            subtitle="Benchmark pricing across Egypt’s primary residential markets"
            action={
              <Link to="/market" className="text-xs font-semibold text-[#0D9488] hover:underline">
                Market Insights →
              </Link>
            }
          />
          <div className="mt-4 h-68 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topCities} margin={{ top: 8, right: 12, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="city" tick={{ fontSize: 11, fill: '#475569' }} angle={-15} textAnchor="end" height={48} />
                <YAxis tick={{ fontSize: 11, fill: '#475569' }} tickFormatter={(v) => `${Math.round(v / 1000)}K`} />
                <Tooltip formatter={(v: unknown) => [`${Number(v).toLocaleString()} EGP/m²`, 'Median Price / m²']} />
                <Bar dataKey="median_price_per_sqm_egp" fill="#101B2D" radius={[4, 4, 0, 0]} maxBarSize={42} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
          <SectionHeader
            title="Historical Market Price Trajectory (2022–2026)"
            subtitle="Long-term Egyptian residential price per square meter appreciation"
          />
          <div className="mt-4 h-68 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary.market_trends} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                <defs>
                  <linearGradient id="overviewGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0D9488" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#0D9488" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="month" tick={{ fontSize: 10, fill: '#475569' }} />
                <YAxis tick={{ fontSize: 10, fill: '#475569' }} tickFormatter={(v) => `${Math.round(v / 1000)}K`} />
                <Tooltip formatter={(v: unknown) => [`${Number(v).toLocaleString()} EGP/m²`, 'Market Index']} />
                <Area
                  type="monotone"
                  dataKey="avg_price_per_sqm_egp"
                  stroke="#0D9488"
                  strokeWidth={2.5}
                  fill="url(#overviewGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Latest Recommendations + Top Screened Opportunities */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Latest Investment Recommendations */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-5">
          <SectionHeader
            title="Latest Investment Recommendations"
            subtitle="Recent property evaluations and advisory verdicts"
            action={
              <Link to="/reports" className="text-xs font-semibold text-[#0D9488] hover:underline">
                All Reports →
              </Link>
            }
          />
          {summary.recent_analyses.length === 0 ? (
            <div className="mt-4 rounded-lg border border-dashed border-slate-300 bg-[#F5F7FA] p-8 text-center">
              <TrendingUp className="mx-auto h-8 w-8 text-slate-400" />
              <p className="mt-2 text-xs font-semibold text-[#101B2D]">No property evaluations yet</p>
              <p className="mt-1 text-xs text-slate-500">
                Evaluate any property on the right or visit Explore Properties to receive BUY / HOLD / AVOID insights.
              </p>
            </div>
          ) : (
            <div className="mt-4 space-y-3">
              {summary.recent_analyses.slice(0, 4).map((item) => (
                <Link
                  key={item.analysis_id}
                  to={`/report/${item.analysis_id}`}
                  className="flex items-center gap-3 rounded-xl border border-slate-200/80 bg-[#F5F7FA] p-3 transition hover:border-slate-300 hover:bg-white"
                >
                  <img
                    src={getPropertyImage(item.property_type)}
                    alt={item.property_type}
                    className="h-14 w-16 shrink-0 rounded-lg object-cover"
                  />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-xs font-bold text-[#101B2D]">
                        {formatPropertyTitle(item.property_type, item.location, item.city)}
                      </p>
                      <RecommendationBadge decision={normalizeVerdict(item.decision)} size="sm" />
                    </div>
                    <div className="mt-1 flex items-center justify-between text-[11px] text-slate-500">
                      <span className="tabular-nums font-medium">{formatCompactEGP(item.asking_price_egp)}</span>
                      <span>
                        Yield: <strong className="text-[#0D9488]">{item.net_rental_yield_pct ?? '—'}%</strong> · Score{' '}
                        <strong className="text-[#101B2D]">{item.decision_score}/100</strong>
                      </span>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>

        {/* High-Potential Opportunities */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-7">
          <SectionHeader
            title="Top Investment Opportunities"
            subtitle="Attractive yield profiles and below-median market listings"
            action={
              <Link to="/explore" className="text-xs font-semibold text-[#0D9488] hover:underline">
                Browse All →
              </Link>
            }
          />
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="py-2.5 pr-3">Property</th>
                  <th className="py-2.5 pr-3">Area</th>
                  <th className="py-2.5 pr-3">Asking Price</th>
                  <th className="py-2.5 pr-3">Key Indicator</th>
                  <th className="py-2.5 pr-3">Risk</th>
                  <th className="py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {summary.investment_opportunities.slice(0, 6).map((opp) => (
                  <tr key={opp.property_id} className="hover:bg-slate-50/80">
                    <td className="py-2.5 pr-3">
                      <div className="font-bold text-[#101B2D]">{opp.property_id}</div>
                      <div className="text-[11px] text-slate-500">
                        {opp.city} · {opp.location}
                      </div>
                    </td>
                    <td className="py-2.5 pr-3 tabular-nums text-slate-600">{opp.area_sqm} m²</td>
                    <td className="py-2.5 pr-3 font-semibold text-[#101B2D] tabular-nums">
                      {formatEGP(opp.asking_price_egp)}
                    </td>
                    <td className="py-2.5 pr-3 font-semibold text-[#0D9488] tabular-nums">
                      {opp.cap_rate_pct !== undefined
                        ? `Cap Rate ${opp.cap_rate_pct}%`
                        : `${opp.discount_vs_city_pct}% vs city`}
                    </td>
                    <td className="py-2.5 pr-3">
                      <RiskBadge level={opp.risk_level} />
                    </td>
                    <td className="py-2.5 text-right">
                      <button
                        type="button"
                        disabled={runningId === opp.property_id}
                        onClick={() => handleEvaluate(opp.property_id)}
                        className="inline-flex items-center gap-1 rounded-md bg-[#101B2D] px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-[#0D9488] disabled:opacity-50"
                      >
                        <Play className="h-3 w-3" />
                        {runningId === opp.property_id ? 'Evaluating...' : 'Evaluate'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
