import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Globe2, Layers, MapPin, TrendingUp } from 'lucide-react';
import { api, formatEGP } from '../services/api';
import type { DashboardSummary } from '../types/api';
import { ErrorBanner, KpiCard, LoadingState, SectionHeader } from '../components/ui';

const REGION_TABS = [
  'All Markets',
  'New Cairo',
  '5th Settlement',
  'New Administrative Capital',
  'Sheikh Zayed',
  '6th of October',
  'Maadi',
  'Nasr City',
  'Heliopolis',
  'Other Markets',
] as const;

type RegionTab = (typeof REGION_TABS)[number];

const MAJOR_TABS = new Set([
  'New Cairo',
  'New Administrative Capital',
  'Sheikh Zayed',
  '6th of October',
  'Maadi',
  'Nasr City',
  'Heliopolis',
]);

export function MarketIntelligencePage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeRegion, setActiveRegion] = useState<RegionTab>('All Markets');

  useEffect(() => {
    api
      .getDashboardSummary()
      .then(setSummary)
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load market insights'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState message="Loading Egyptian real estate market insights..." />;
  if (error || !summary) return <ErrorBanner message={error || 'Market data unavailable'} />;

  const matchingCityStats = summary.city_statistics.filter((c) => {
    if (activeRegion === 'All Markets') return true;
    if (activeRegion === '5th Settlement') return c.city === 'New Cairo';
    if (activeRegion === 'Other Markets') return !MAJOR_TABS.has(c.city);
    return c.city === activeRegion;
  });

  const matchingSnapshots = summary.market_snapshots.filter((s) => {
    if (activeRegion === 'All Markets') return true;
    if (activeRegion === '5th Settlement') return s.location.toLowerCase().includes('fifth settlement');
    if (activeRegion === 'Other Markets') return !MAJOR_TABS.has(s.city);
    return s.city === activeRegion;
  });

  const totalListings = matchingCityStats.reduce((acc, c) => acc + c.listings_count, 0);
  const weightedAvgPpsm =
    totalListings > 0
      ? Math.round(
          matchingCityStats.reduce((acc, c) => acc + c.avg_price_per_sqm_egp * c.listings_count, 0) / totalListings
        )
      : null;

  const avgDemand =
    matchingSnapshots.length > 0
      ? (matchingSnapshots.reduce((acc, s) => acc + s.demand_score, 0) / matchingSnapshots.length).toFixed(1)
      : null;

  const avg12mGrowth =
    matchingSnapshots.length > 0
      ? (matchingSnapshots.reduce((acc, s) => acc + s.growth_12m_pct, 0) / matchingSnapshots.length).toFixed(2)
      : null;

  const avgGrossYield =
    matchingSnapshots.length > 0
      ? (matchingSnapshots.reduce((acc, s) => acc + s.base_gross_yield_pct, 0) / matchingSnapshots.length).toFixed(2)
      : null;

  return (
    <div className="space-y-6">
      {/* Header & Location Tabs */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-[#0D9488]">
          Egypt Market Intelligence
        </p>
        <h1 className="mt-1 text-xl font-bold tracking-tight text-[#101B2D]">Market Insights</h1>
        <p className="mt-1 text-xs text-slate-500">
          Historical property price trends, 12-month growth benchmarks, buyer demand, and district pricing across Egypt.
        </p>

        <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
          {REGION_TABS.map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setActiveRegion(tab)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                activeRegion === tab
                  ? 'bg-[#101B2D] text-white'
                  : 'border border-slate-200 bg-[#F5F7FA] text-slate-700 hover:bg-slate-100'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </section>

      {/* Regional KPIs */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          title="Avg Price / m²"
          value={weightedAvgPpsm ? `${weightedAvgPpsm.toLocaleString()} EGP` : 'Unavailable'}
          subtitle={`${totalListings.toLocaleString()} tracked properties`}
          icon={<MapPin className="h-4 w-4" />}
          tone="navy"
        />
        <KpiCard
          title="12-Month Market Growth"
          value={avg12mGrowth ? `+${avg12mGrowth}%` : 'Unavailable'}
          subtitle="Annual price appreciation"
          icon={<TrendingUp className="h-4 w-4" />}
          tone="teal"
        />
        <KpiCard
          title="Buyer Demand"
          value={avgDemand ? `${avgDemand} / 100` : 'Unavailable'}
          subtitle={avgDemand && Number(avgDemand) >= 75 ? 'High investor activity' : 'Moderate demand'}
          icon={<Globe2 className="h-4 w-4" />}
          tone="gold"
        />
        <KpiCard
          title="Market Gross Yield"
          value={avgGrossYield ? `${avgGrossYield}%` : 'Unavailable'}
          subtitle="District rental benchmark"
          icon={<Layers className="h-4 w-4" />}
          tone="slate"
        />
      </section>

      {/* Historical Trends + Benchmark Comparison */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
          <SectionHeader
            title="Historical Property Price Trends (2022–2026)"
            subtitle="Average price per square meter trajectory (EGP / m²)"
          />
          <div className="mt-4 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary.market_trends} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                <defs>
                  <linearGradient id="mktGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0D9488" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#0D9488" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `${Math.round(v / 1000)}K`} />
                <Tooltip formatter={(v: unknown) => [`${Number(v).toLocaleString()} EGP/m²`, 'Avg Price/m²']} />
                <Area type="monotone" dataKey="avg_price_per_sqm_egp" stroke="#0D9488" strokeWidth={2.5} fill="url(#mktGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
          <SectionHeader
            title="Market Benchmark Comparison (EGP / m²)"
            subtitle="Mean vs. median asking price per square meter across Egyptian cities"
          />
          <div className="mt-4 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.city_statistics.slice(0, 10)} margin={{ top: 8, right: 12, left: 0, bottom: 26 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="city" tick={{ fontSize: 10 }} angle={-20} textAnchor="end" height={58} />
                <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `${Math.round(v / 1000)}K`} />
                <Tooltip formatter={(v: unknown) => `${Number(v).toLocaleString()} EGP/m²`} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="median_price_per_sqm_egp" name="Median EGP/m²" fill="#0D9488" radius={[4, 4, 0, 0]} />
                <Bar dataKey="avg_price_per_sqm_egp" name="Mean EGP/m²" fill="#101B2D" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Supply vs Demand Index + Location Insights */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-5">
          <SectionHeader
            title="Demand vs. Supply Dynamics"
            subtitle="Indexed buyer demand and inventory supply (Base 100)"
          />
          <div className="mt-4 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={summary.market_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="demand_index" name="Buyer Demand Index" stroke="#0D9488" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="supply_index" name="Market Supply Index" stroke="#C5A46D" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] xl:col-span-7">
          <SectionHeader
            title={`Location-Based Market Insights — ${activeRegion}`}
            subtitle="Submarket pricing, appreciation, and rental yield benchmarks"
          />
          {matchingSnapshots.length === 0 ? (
            <div className="mt-4 rounded-lg border border-dashed border-slate-200 bg-[#F5F7FA] p-6 text-xs text-slate-500">
              Detailed submarket growth snapshots are not published for {activeRegion}. Refer to the city-wide pricing table below.
            </div>
          ) : (
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
              {matchingSnapshots.map((s) => (
                <div key={`${s.city}-${s.location}`} className="rounded-xl border border-slate-200 bg-[#F5F7FA] p-3.5">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-[#0D9488]">{s.city}</p>
                      <h3 className="text-sm font-bold text-[#101B2D]">{s.location}</h3>
                    </div>
                    <span className="rounded bg-[#101B2D] px-2 py-0.5 text-[10px] font-bold text-[#C5A46D] tabular-nums">
                      Demand {s.demand_score}/100
                    </span>
                  </div>
                  <div className="mt-2.5 grid grid-cols-3 gap-2 text-[11px]">
                    <div>
                      <span className="text-slate-400">Price / m²</span>
                      <p className="font-bold text-[#101B2D] tabular-nums">{formatEGP(s.avg_price_per_sqm_egp)}</p>
                    </div>
                    <div>
                      <span className="text-slate-400">12M Growth</span>
                      <p className="font-bold text-[#0D9488] tabular-nums">+{s.growth_12m_pct}%</p>
                    </div>
                    <div>
                      <span className="text-slate-400">Gross Yield</span>
                      <p className="font-bold text-[#101B2D] tabular-nums">{s.base_gross_yield_pct}%</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
