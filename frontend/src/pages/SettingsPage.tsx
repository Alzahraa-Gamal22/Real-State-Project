import React, { useEffect, useState } from 'react';
import { CheckCircle2, Database, FileCheck2, ShieldCheck, Sliders } from 'lucide-react';
import { api } from '../services/api';
import type { DataQualityReport } from '../types/api';
import { ErrorBanner, LoadingState } from '../components/ui';

export function SettingsPage() {
  const [quality, setQuality] = useState<DataQualityReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [currencyDisplay, setCurrencyDisplay] = useState(() => localStorage.getItem('egyptprop_currency_fmt') || 'full');
  const [savedNotice, setSavedNotice] = useState(false);

  useEffect(() => {
    api
      .getDataQuality()
      .then(setQuality)
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load methodology metadata'))
      .finally(() => setLoading(false));
  }, []);

  const handleSavePrefs = (e: React.FormEvent) => {
    e.preventDefault();
    localStorage.setItem('egyptprop_currency_fmt', currencyDisplay);
    setSavedNotice(true);
    setTimeout(() => setSavedNotice(false), 2500);
  };

  if (loading) return <LoadingState message="Loading investor preferences & data methodology..." />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
        <h1 className="text-xl font-bold tracking-tight text-[#101B2D]">Settings & Methodology</h1>
        <p className="mt-1 text-xs text-slate-500">
          Customize your display preferences and review data sources, coverage, and valuation methodology.
        </p>
      </section>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Investor Display Preferences */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:col-span-5">
          <h2 className="flex items-center gap-2 text-sm font-bold text-[#101B2D]">
            <Sliders className="h-4 w-4 text-[#0D9488]" />
            Display Preferences
          </h2>
          <form onSubmit={handleSavePrefs} className="mt-4 space-y-4">
            <div>
              <label htmlFor="pref-currency" className="block text-xs font-semibold text-slate-700">
                Valuation Display Format
              </label>
              <select
                id="pref-currency"
                value={currencyDisplay}
                onChange={(e) => setCurrencyDisplay(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-[#101B2D]"
              >
                <option value="full">Full EGP Figures (e.g., 7,500,000 EGP)</option>
                <option value="compact">Compact Millions (e.g., 7.50M EGP)</option>
              </select>
            </div>

            <button
              type="submit"
              className="rounded-lg bg-[#101B2D] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0D9488]"
            >
              Save Preferences
            </button>

            {savedNotice && (
              <p className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0D9488] ml-3">
                <CheckCircle2 className="h-3.5 w-3.5" /> Preferences saved
              </p>
            )}
          </form>
        </section>

        {/* Data & Methodology Overview (Section 3.F) */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] lg:col-span-7">
          <h2 className="flex items-center gap-2 text-sm font-bold text-[#101B2D]">
            <Database className="h-4 w-4 text-[#0D9488]" />
            Data & Methodology
          </h2>

          {quality && (
            <div className="mt-4 space-y-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
                <div className="rounded-lg bg-[#F5F7FA] p-3 border border-slate-200/80">
                  <span className="text-[10px] uppercase text-slate-500">Tracked Properties</span>
                  <p className="mt-1 text-base font-bold text-[#101B2D] tabular-nums">
                    {quality.total_records.toLocaleString()}
                  </p>
                </div>
                <div className="rounded-lg bg-[#F5F7FA] p-3 border border-slate-200/80">
                  <span className="text-[10px] uppercase text-slate-500">Median Market Price / m²</span>
                  <p className="mt-1 text-base font-bold text-[#0D9488] tabular-nums">
                    {Math.round(quality.price_per_sqm_summary_egp?.median || 0).toLocaleString()} EGP
                  </p>
                </div>
                <div className="rounded-lg bg-[#F5F7FA] p-3 border border-slate-200/80">
                  <span className="text-[10px] uppercase text-slate-500">Last Dataset Update</span>
                  <p className="mt-1 text-xs font-bold text-[#101B2D]">
                    {new Date(quality.generated_at_utc).toLocaleDateString()}
                  </p>
                </div>
              </div>

              <div className="space-y-2 text-xs text-slate-600">
                <p>
                  <strong className="text-[#101B2D]">Data Sources:</strong> Observed public Egyptian property listings, district market benchmarks, and historical residential price indices (2022–2026).
                </p>
                <p>
                  <strong className="text-[#101B2D]">Valuation & Financial Methodology:</strong> Fair value is estimated via similarity-weighted comparable sales in the same district or city. Financial projections incorporate vacancy stress-testing, operating expenses, finishing capex, and financing terms.
                </p>
                <p>
                  <strong className="text-[#101B2D]">Data Completeness & Reliability:</strong> Duplicate records and extreme price-per-square-meter anomalies are filtered out from market medians. Asking prices represent advertised market listings rather than registered closing deeds.
                </p>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
