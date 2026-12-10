import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  CheckCircle2,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import type { AnalysisResult, RecentAnalysisSummary } from '../types/api';
import { ErrorBanner, LoadingState, RiskBadge, SectionHeader } from '../components/ui';
import { explainRiskForInvestor, formatPropertyTitle } from '../utils/propertyVisuals';

interface RiskCategory {
  key: string;
  label: string;
  score: number | null;
  qualitative?: string;
  description: string;
}

export function RiskAnalysisPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [analyses, setAnalyses] = useState<RecentAnalysisSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>(searchParams.get('id') || '');
  const [report, setReport] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listAnalyses(100)
      .then((res) => {
        const items = res.items || [];
        setAnalyses(items);
        if (!selectedId && items.length > 0) {
          setSelectedId(items[0].analysis_id);
        } else if (items.length === 0) {
          setLoading(false);
        }
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Unable to load risk reports');
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    api
      .getAnalysisById(selectedId)
      .then(setReport)
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load property risk assessment'))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const handleSelectChange = (id: string) => {
    setSelectedId(id);
    setSearchParams({ id });
  };

  if (loading) return <LoadingState message="Loading investment risk assessment..." />;
  if (error) return <ErrorBanner message={error} />;

  if (!report) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-12 text-center">
        <ShieldAlert className="mx-auto h-10 w-10 text-slate-300" />
        <h1 className="mt-3 text-base font-bold text-[#101B2D]">No Property Risk Assessment Available</h1>
        <p className="mt-1 text-xs text-slate-500">
          Evaluate any property from Explore Properties to inspect its 9-category investment risk breakdown.
        </p>
        <Link
          to="/explore"
          className="mt-4 inline-flex items-center rounded-lg bg-[#101B2D] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0D9488]"
        >
          Explore Properties
        </Link>
      </div>
    );
  }

  const rsk = report.analytical_evidence.risk_assessment;
  const dims = rsk?.dimensions || {};

  // Estimate qualitative liquidity indicator cleanly for the chart only if numeric is unavailable
  const liqText = (rsk?.liquidity_risk || '').toLowerCase();
  const liquidityScoreDisplay = liqText.includes('low-medium')
    ? 30
    : liqText.includes('low')
    ? 22
    : liqText.includes('high')
    ? 72
    : 45;

  const categories: RiskCategory[] = [
    {
      key: 'legal',
      label: 'Legal Risk',
      score: dims.legal ?? null,
      description: 'Title registration status, ownership clarity, and documentation verification.',
    },
    {
      key: 'financial',
      label: 'Financial Risk',
      score: dims.financial ?? null,
      description: 'Debt service sensitivity, financing structure, and installment leverage risk.',
    },
    {
      key: 'market_volatility',
      label: 'Market Volatility',
      score: dims.market_volatility ?? null,
      description: 'Historical price dispersion and macroeconomic sensitivity in the submarket.',
    },
    {
      key: 'construction',
      label: 'Construction Risk',
      score: dims.construction ?? null,
      description: 'Delivery timeline exposure, permitting, and developer completion standing.',
    },
    {
      key: 'flood',
      label: 'Flood Risk',
      score: dims.flood ?? null,
      description: 'Site drainage, topography, and extreme-weather physical asset exposure.',
    },
    {
      key: 'location',
      label: 'Location Risk',
      score: dims.location ?? null,
      description: 'Neighborhood infrastructure maturity, accessibility, and district demand stability.',
    },
    {
      key: 'liquidity',
      label: 'Liquidity Risk',
      score: rsk ? liquidityScoreDisplay : null,
      qualitative: rsk?.liquidity_risk,
      description: 'Expected resale velocity and secondary buyer depth in this price tier.',
    },
    {
      key: 'vacancy',
      label: 'Vacancy Risk',
      score: dims.vacancy ?? null,
      description: 'Tenant demand depth and risk of extended unleased holding periods.',
    },
    {
      key: 'maintenance',
      label: 'Maintenance Risk',
      score: dims.maintenance ?? null,
      description: 'Building age, finishing condition, and ongoing capital expenditure needs.',
    },
  ];

  const chartData = categories
    .filter((c) => c.score !== null)
    .map((c) => ({ category: c.label.replace(' Risk', ''), score: Number(c.score) }));

  return (
    <div className="space-y-6">
      {/* Header + Property Switcher */}
      <section className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:flex-row lg:items-center">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-[#0D9488]">
            Nine-Factor Due Diligence
          </p>
          <h1 className="mt-1 text-xl font-bold tracking-tight text-[#101B2D]">Investment Risk Analysis</h1>
          <p className="mt-1 text-xs text-slate-500">
            Evaluating:{' '}
            <strong className="text-[#101B2D]">
              {formatPropertyTitle(
                report.property_summary.property_type,
                report.property_summary.location,
                report.property_summary.city
              )}
            </strong>{' '}
            ({report.listing_id})
          </p>
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor="risk-prop-select" className="text-xs font-semibold text-slate-600">
            Analyzed Property:
          </label>
          <select
            id="risk-prop-select"
            value={selectedId}
            onChange={(e) => handleSelectChange(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-[#101B2D]"
          >
            {analyses.map((a) => (
              <option key={a.analysis_id} value={a.analysis_id}>
                {a.listing_id} — {a.city || a.location} ({a.risk_level})
              </option>
            ))}
          </select>
        </div>
      </section>

      {!rsk ? (
        <ErrorBanner title="Risk Assessment Unavailable" message="This property evaluation did not produce a risk profile." />
      ) : (
        <>
          {/* Overall Risk Summary + Charts */}
          <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-[#101B2D]">Overall Investment Risk</h2>
                <RiskBadge level={rsk.risk_level} />
              </div>

              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-4xl font-extrabold text-[#101B2D] tabular-nums">
                  {rsk.overall_risk_score}
                </span>
                <span className="text-sm font-semibold text-slate-400">/ 10</span>
                <span className="ml-auto rounded bg-[#F5F7FA] px-2.5 py-1 text-xs font-bold text-slate-700 tabular-nums border border-slate-200">
                  Index: {rsk.risk_score_0_100}/100
                </span>
              </div>

              <p className="mt-4 rounded-lg bg-[#F5F7FA] p-3.5 text-xs leading-relaxed text-slate-700 border border-slate-200/80">
                {explainRiskForInvestor(rsk.overall_risk_score, rsk.risk_level)}
              </p>

              <dl className="mt-4 space-y-2 text-xs">
                <div className="flex justify-between border-b border-slate-100 pb-2">
                  <dt className="text-slate-500">Legal Verification</dt>
                  <dd className="font-semibold text-[#101B2D]">{rsk.legal_risk_status}</dd>
                </div>
                <div className="flex justify-between border-b border-slate-100 pb-2">
                  <dt className="text-slate-500">Delivery Standing</dt>
                  <dd className="font-semibold text-[#101B2D]">{rsk.developer_delivery_risk}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-slate-500">Exit Liquidity</dt>
                  <dd className="font-semibold text-[#101B2D]">{rsk.liquidity_risk}</dd>
                </div>
              </dl>
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-4">
              <SectionHeader title="Risk Radar Profile" subtitle="Exposure balance across risk categories (0–100)" />
              <div className="mt-3 h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={chartData}>
                    <PolarGrid stroke="#CBD5E1" />
                    <PolarAngleAxis dataKey="category" tick={{ fontSize: 10, fill: '#334155' }} />
                    <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 9 }} />
                    <Radar name="Risk Exposure" dataKey="score" stroke="#101B2D" fill="#0D9488" fillOpacity={0.35} />
                    <Tooltip />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-4">
              <SectionHeader title="Category Severity Ranking" subtitle="Higher score indicates higher due-diligence priority" />
              <div className="mt-3 h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={[...chartData].sort((a, b) => b.score - a.score)} layout="vertical" margin={{ left: 26, right: 16 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
                    <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} />
                    <YAxis dataKey="category" type="category" tick={{ fontSize: 10 }} width={92} />
                    <Tooltip />
                    <Bar dataKey="score" fill="#101B2D" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          {/* 9 Category Cards Grid */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
            <SectionHeader
              title="Detailed Nine-Category Risk Assessment"
              subtitle="Comprehensive property, legal, financial, and environmental risk scores"
            />
            <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
              {categories.map((cat) => {
                const val = cat.score;
                const badgeColor =
                  val === null
                    ? 'bg-slate-100 text-slate-600'
                    : val >= 55
                    ? 'bg-rose-50 text-rose-800 border border-rose-200'
                    : val >= 35
                    ? 'bg-amber-50 text-amber-800 border border-amber-200'
                    : 'bg-teal-50 text-teal-800 border border-teal-200';
                const barColor =
                  val === null ? 'bg-slate-300' : val >= 55 ? 'bg-rose-600' : val >= 35 ? 'bg-amber-500' : 'bg-[#0D9488]';

                return (
                  <div key={cat.key} className="rounded-xl border border-slate-200 bg-[#F5F7FA] p-4">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-xs font-bold text-[#101B2D]">{cat.label}</h3>
                      <span className={`rounded px-2 py-0.5 text-[11px] font-bold tabular-nums ${badgeColor}`}>
                        {cat.qualitative ? cat.qualitative : val !== null ? `${val.toFixed(1)} / 100` : 'Unavailable'}
                      </span>
                    </div>
                    <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                      <div
                        className={`h-full rounded-full ${barColor}`}
                        style={{ width: `${val !== null ? Math.min(100, Math.max(4, val)) : 0}%` }}
                      />
                    </div>
                    <p className="mt-2 text-[11px] leading-relaxed text-slate-600">{cat.description}</p>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Drivers & Mitigations */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <section className="rounded-xl border border-rose-200/80 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
              <h2 className="flex items-center gap-2 text-sm font-bold text-rose-900">
                <ShieldAlert className="h-4 w-4 text-rose-600" />
                Identified Risk Flags
              </h2>
              <ul className="mt-3 space-y-2 text-xs text-slate-700">
                {rsk.risk_flags.length === 0 ? (
                  <li className="text-slate-400">No elevated risk flags triggered.</li>
                ) : (
                  rsk.risk_flags.map((f, i) => (
                    <li key={i} className="rounded-lg bg-rose-50/60 p-2.5 border border-rose-100">
                      {f}
                    </li>
                  ))
                )}
              </ul>
            </section>

            <section className="rounded-xl border border-teal-200/80 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
              <h2 className="flex items-center gap-2 text-sm font-bold text-teal-900">
                <ShieldCheck className="h-4 w-4 text-[#0D9488]" />
                Recommended Investor Protections
              </h2>
              <ul className="mt-3 space-y-2 text-xs text-slate-700">
                {rsk.mitigations.length === 0 ? (
                  <li className="text-slate-400">Proceed with standard legal title inspection.</li>
                ) : (
                  rsk.mitigations.map((m, i) => (
                    <li key={i} className="flex items-start gap-2 rounded-lg bg-teal-50/50 p-2.5 border border-teal-100">
                      <CheckCircle2 className="h-3.5 w-3.5 text-[#0D9488] shrink-0 mt-0.5" />
                      <span>{m}</span>
                    </li>
                  ))
                )}
              </ul>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
