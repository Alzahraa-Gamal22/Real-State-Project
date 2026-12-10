import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Bath,
  BedDouble,
  Check,
  ChevronLeft,
  ChevronRight,
  GitCompareArrows,
  Loader2,
  MapPin,
  Maximize2,
  Play,
  Plus,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react';
import { api, formatEGP } from '../services/api';
import type { PropertyRecord, RecentAnalysisSummary } from '../types/api';
import { ErrorBanner, RecommendationBadge, RiskBadge } from '../components/ui';
import {
  formatOriginBadge,
  formatPropertyTitle,
  getPropertyImage,
  normalizeVerdict,
} from '../utils/propertyVisuals';

const CITIES = [
  'All',
  'New Cairo',
  'Sheikh Zayed',
  '6th of October',
  'New Administrative Capital',
  'Maadi',
  'Nasr City',
  'Heliopolis',
  'Mokattam',
  'Giza',
  'Hurghada',
  'Alexandria',
];

const PROPERTY_TYPES = ['All', 'Apartment', 'Duplex', 'Studio', 'Villa', 'Penthouse'];

export function ExplorePage() {
  const navigate = useNavigate();

  const [items, setItems] = useState<PropertyRecord[]>([]);
  const [totalServer, setTotalServer] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 36;
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [analysisByListing, setAnalysisByListing] = useState<Record<string, RecentAnalysisSummary>>({});
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [comparing, setComparing] = useState(false);

  // Filters & sorting
  const [searchQuery, setSearchQuery] = useState('');
  const [cityFilter, setCityFilter] = useState('All');
  const [typeFilter, setTypeFilter] = useState('All');
  const [priceRange, setPriceRange] = useState('all');
  const [areaRange, setAreaRange] = useState('all');
  const [bedroomsFilter, setBedroomsFilter] = useState('all');
  const [riskFilter, setRiskFilter] = useState('all');
  const [recFilter, setRecFilter] = useState('all');
  const [sortBy, setSortBy] = useState('default');

  const [evaluatingId, setEvaluatingId] = useState<string | null>(null);

  // Custom Property Drawer
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [customCity, setCustomCity] = useState('New Cairo');
  const [customLocation, setCustomLocation] = useState('Fifth Settlement');
  const [customType, setCustomType] = useState('Apartment');
  const [customArea, setCustomArea] = useState('175');
  const [customBeds, setCustomBeds] = useState('3');
  const [customBaths, setCustomBaths] = useState('3');
  const [customPrice, setCustomPrice] = useState('7800000');
  const [customFinishing, setCustomFinishing] = useState('Finished');
  const [customStatus, setCustomStatus] = useState('ready');
  const [customRent, setCustomRent] = useState('');
  const [customDownPct, setCustomDownPct] = useState('100');
  const [customRate, setCustomRate] = useState('16');
  const [customTerm, setCustomTerm] = useState('7');
  const [customError, setCustomError] = useState<string | null>(null);
  const [customSubmitting, setCustomSubmitting] = useState(false);

  useEffect(() => {
    api
      .listAnalyses(100)
      .then((res) => {
        const map: Record<string, RecentAnalysisSummary> = {};
        for (const a of res.items || []) {
          if (!map[a.listing_id]) map[a.listing_id] = a;
        }
        setAnalysisByListing(map);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError(null);
    api
      .getProperties({
        page,
        page_size: pageSize,
        city: cityFilter,
        property_type: typeFilter,
        search: searchQuery.trim() || undefined,
      })
      .then((res) => {
        setItems(res.items);
        setTotalServer(res.total);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load properties'))
      .finally(() => setLoading(false));
  }, [page, cityFilter, typeFilter, searchQuery]);

  const filteredItems = useMemo(() => {
    const out = items.filter((p) => {
      if (priceRange === 'under_3m' && p.asking_price_egp >= 3_000_000) return false;
      if (priceRange === '3m_6m' && (p.asking_price_egp < 3_000_000 || p.asking_price_egp > 6_000_000)) return false;
      if (priceRange === '6m_10m' && (p.asking_price_egp < 6_000_000 || p.asking_price_egp > 10_000_000)) return false;
      if (priceRange === 'over_10m' && p.asking_price_egp <= 10_000_000) return false;

      if (areaRange === 'under_100' && p.area_sqm >= 100) return false;
      if (areaRange === '100_160' && (p.area_sqm < 100 || p.area_sqm > 160)) return false;
      if (areaRange === '160_220' && (p.area_sqm < 160 || p.area_sqm > 220)) return false;
      if (areaRange === 'over_220' && p.area_sqm <= 220) return false;

      if (bedroomsFilter !== 'all') {
        if (bedroomsFilter === '4+' ? p.bedrooms < 4 : p.bedrooms !== Number(bedroomsFilter)) return false;
      }

      const analyzed = analysisByListing[p.property_id];
      if (riskFilter !== 'all') {
        if (riskFilter === 'pending' && analyzed) return false;
        if (riskFilter !== 'pending' && (!analyzed || analyzed.risk_level !== riskFilter)) return false;
      }
      if (recFilter !== 'all') {
        if (recFilter === 'pending' && analyzed) return false;
        if (recFilter !== 'pending' && (!analyzed || normalizeVerdict(analyzed.decision) !== recFilter)) return false;
      }

      return true;
    });

    if (sortBy === 'price_asc') out.sort((a, b) => a.asking_price_egp - b.asking_price_egp);
    else if (sortBy === 'price_desc') out.sort((a, b) => b.asking_price_egp - a.asking_price_egp);
    else if (sortBy === 'ppsm_asc') out.sort((a, b) => a.asking_price_per_sqm_egp - b.asking_price_per_sqm_egp);
    else if (sortBy === 'area_desc') out.sort((a, b) => b.area_sqm - a.area_sqm);

    return out;
  }, [items, priceRange, areaRange, bedroomsFilter, riskFilter, recFilter, sortBy, analysisByListing]);

  const handleEvaluateListing = async (propertyId: string) => {
    try {
      setEvaluatingId(propertyId);
      const result = await api.analyzeProperty({ listing_id: propertyId });
      navigate(`/report/${result.analysis_id}`, { state: { analysis: result } });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to evaluate property');
    } finally {
      setEvaluatingId(null);
    }
  };

  const toggleCompare = (propertyId: string) => {
    setCompareIds((prev) =>
      prev.includes(propertyId) ? prev.filter((x) => x !== propertyId) : prev.length < 4 ? [...prev, propertyId] : prev
    );
  };

  const handleCompareSelected = async () => {
    if (compareIds.length < 2) return;
    setComparing(true);
    try {
      const analysisIds: string[] = [];
      for (const pid of compareIds) {
        const existing = analysisByListing[pid];
        if (existing) {
          analysisIds.push(existing.analysis_id);
        } else {
          const res = await api.analyzeProperty({ listing_id: pid });
          analysisIds.push(res.analysis_id);
        }
      }
      navigate(`/compare?ids=${analysisIds.join(',')}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Comparison failed');
    } finally {
      setComparing(false);
    }
  };

  const handleCustomSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setCustomError(null);
    const areaVal = Number(customArea);
    const priceVal = Number(customPrice);
    if (!customLocation.trim()) {
      setCustomError('Please enter a district or compound name.');
      return;
    }
    if (Number.isNaN(areaVal) || areaVal <= 10) {
      setCustomError('Property area must be greater than 10 m².');
      return;
    }
    if (Number.isNaN(priceVal) || priceVal <= 0) {
      setCustomError('Asking price must be positive.');
      return;
    }

    try {
      setCustomSubmitting(true);
      const downPct = Number(customDownPct) / 100;
      const result = await api.analyzeProperty({
        city: customCity,
        location: customLocation.trim(),
        property_type: customType,
        area_sqm: areaVal,
        bedrooms: Number(customBeds) || 0,
        bathrooms: Number(customBaths) || 0,
        asking_price_egp: priceVal,
        finishing_level: customFinishing,
        construction_status: customStatus,
        expected_monthly_rent_egp: customRent ? Number(customRent) : undefined,
        down_payment_pct: downPct < 1 ? downPct : undefined,
        interest_rate: downPct < 1 ? Number(customRate) / 100 : undefined,
        loan_term_years: downPct < 1 ? Number(customTerm) : undefined,
      });
      setDrawerOpen(false);
      navigate(`/report/${result.analysis_id}`, { state: { analysis: result } });
    } catch (err) {
      setCustomError(err instanceof Error ? err.message : 'Valuation failed');
    } finally {
      setCustomSubmitting(false);
    }
  };

  const totalPages = Math.max(1, Math.ceil(totalServer / pageSize));

  return (
    <div className="space-y-5 pb-16">
      {/* Header */}
      <section className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(16,27,45,0.04)] sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[#101B2D]">Explore Egyptian Properties</h1>
          <p className="mt-1 text-xs text-slate-500">
            Browse {totalServer.toLocaleString()} properties, compare opportunities side-by-side, or run a custom investment valuation.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setDrawerOpen(true)}
          className="inline-flex items-center gap-2 rounded-lg bg-[#0D9488] px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-teal-700"
        >
          <Plus className="h-4 w-4" />
          Evaluate Custom Property
        </button>
      </section>

      {/* Filters */}
      <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-[0_1px_2px_rgba(16,27,45,0.04)]">
        <search className="space-y-3">
          <div className="flex flex-col gap-3 lg:flex-row">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="search"
                aria-label="Search properties"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                  setPage(1);
                }}
                placeholder="Search by listing ID, compound, or Egyptian neighborhood..."
                className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-xs text-[#101B2D] focus:border-[#0D9488] focus:outline-none"
              />
            </div>

            <div className="flex items-center gap-2">
              <SlidersHorizontal className="h-3.5 w-3.5 text-slate-400" />
              <select
                aria-label="Sort listings"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-[#101B2D]"
              >
                <option value="default">Sort: Featured</option>
                <option value="price_asc">Price: Low to High</option>
                <option value="price_desc">Price: High to Low</option>
                <option value="ppsm_asc">Price / m²: Low to High</option>
                <option value="area_desc">Area: Largest First</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 lg:grid-cols-7">
            <select
              aria-label="Filter by location"
              value={cityFilter}
              onChange={(e) => {
                setCityFilter(e.target.value);
                setPage(1);
              }}
              className="rounded-lg border border-slate-200 bg-[#F5F7FA] px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              {CITIES.map((c) => (
                <option key={c} value={c}>
                  {c === 'All' ? 'Location: All Cities' : c}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by property type"
              value={typeFilter}
              onChange={(e) => {
                setTypeFilter(e.target.value);
                setPage(1);
              }}
              className="rounded-lg border border-slate-200 bg-[#F5F7FA] px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              {PROPERTY_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t === 'All' ? 'Type: All' : t}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by price range"
              value={priceRange}
              onChange={(e) => setPriceRange(e.target.value)}
              className="rounded-lg border border-slate-200 bg-[#F5F7FA] px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="all">Price: Any</option>
              <option value="under_3m">&lt; 3M EGP</option>
              <option value="3m_6m">3M – 6M EGP</option>
              <option value="6m_10m">6M – 10M EGP</option>
              <option value="over_10m">&gt; 10M EGP</option>
            </select>

            <select
              aria-label="Filter by area"
              value={areaRange}
              onChange={(e) => setAreaRange(e.target.value)}
              className="rounded-lg border border-slate-200 bg-[#F5F7FA] px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="all">Area: Any</option>
              <option value="under_100">&lt; 100 m²</option>
              <option value="100_160">100 – 160 m²</option>
              <option value="160_220">160 – 220 m²</option>
              <option value="over_220">&gt; 220 m²</option>
            </select>

            <select
              aria-label="Filter by bedrooms"
              value={bedroomsFilter}
              onChange={(e) => setBedroomsFilter(e.target.value)}
              className="rounded-lg border border-slate-200 bg-[#F5F7FA] px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="all">Bedrooms: Any</option>
              <option value="1">1 Bedroom</option>
              <option value="2">2 Bedrooms</option>
              <option value="3">3 Bedrooms</option>
              <option value="4+">4+ Bedrooms</option>
            </select>

            <select
              aria-label="Filter by risk level"
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="rounded-lg border border-slate-200 bg-[#F5F7FA] px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="all">Risk: Any</option>
              <option value="Low">Low Risk</option>
              <option value="Medium">Medium Risk</option>
              <option value="High">High Risk</option>
              <option value="pending">Not Evaluated</option>
            </select>

            <select
              aria-label="Filter by recommendation"
              value={recFilter}
              onChange={(e) => setRecFilter(e.target.value)}
              className="rounded-lg border border-slate-200 bg-[#F5F7FA] px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="all">Verdict: Any</option>
              <option value="BUY">BUY</option>
              <option value="HOLD">HOLD</option>
              <option value="AVOID">AVOID</option>
              <option value="pending">Not Evaluated</option>
            </select>
          </div>
        </search>
      </section>

      {error && <ErrorBanner message={error} />}

      {/* Property Cards Grid */}
      {loading ? (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="h-80 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      ) : filteredItems.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <p className="text-sm font-bold text-[#101B2D]">No matching properties on this page</p>
          <p className="mt-1 text-xs text-slate-500">Adjust your filters or reset to browse all listings.</p>
          <button
            type="button"
            onClick={() => {
              setPriceRange('all');
              setAreaRange('all');
              setBedroomsFilter('all');
              setRiskFilter('all');
              setRecFilter('all');
              setCityFilter('All');
              setTypeFilter('All');
              setSearchQuery('');
            }}
            className="mt-4 rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-[#101B2D] hover:bg-slate-50"
          >
            Reset Filters
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {filteredItems.map((p) => {
            const analyzed = analysisByListing[p.property_id];
            const isSelected = compareIds.includes(p.property_id);

            return (
              <article
                key={p.property_id}
                className={`flex flex-col overflow-hidden rounded-xl border bg-white shadow-[0_1px_2px_rgba(16,27,45,0.04)] transition hover:shadow-md ${
                  isSelected ? 'border-[#0D9488] ring-1 ring-[#0D9488]' : 'border-slate-200 hover:border-slate-300'
                }`}
              >
                <div className="relative h-44 w-full overflow-hidden bg-slate-200">
                  <img
                    src={getPropertyImage(p.property_type)}
                    alt={formatPropertyTitle(p.property_type, p.location, p.city)}
                    className="h-full w-full object-cover"
                    loading="lazy"
                  />
                  <div className="absolute inset-x-0 top-0 flex items-center justify-between p-3 bg-gradient-to-b from-black/55 to-transparent">
                    <span className="rounded bg-[#101B2D]/90 px-2 py-0.5 text-[10px] font-bold text-white">
                      {p.property_id}
                    </span>
                    <span className="rounded bg-white/95 px-2 py-0.5 text-[10px] font-semibold text-[#101B2D]">
                      {formatOriginBadge(p.is_synthetic)}
                    </span>
                  </div>
                  <div className="absolute bottom-2.5 left-3">
                    <span className="rounded bg-[#101B2D]/90 px-2 py-0.5 text-[10px] font-semibold text-white">
                      {p.property_type}
                    </span>
                  </div>
                </div>

                <div className="flex flex-1 flex-col p-4">
                  <h3 className="line-clamp-1 text-sm font-bold text-[#101B2D]">
                    {formatPropertyTitle(p.property_type, p.location, p.city)}
                  </h3>
                  <p className="mt-1 flex items-center gap-1 truncate text-xs text-slate-500">
                    <MapPin className="h-3.5 w-3.5 shrink-0 text-[#0D9488]" />
                    <span>
                      {p.city && p.city !== 'Unspecified' ? `${p.city} · ` : ''}
                      {p.location}
                    </span>
                  </p>

                  <div className="mt-3 flex items-baseline justify-between border-y border-slate-100 py-2.5">
                    <div>
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Asking Price</p>
                      <p className="text-base font-extrabold text-[#101B2D] tabular-nums">{formatEGP(p.asking_price_egp)}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Price / m²</p>
                      <p className="text-xs font-bold text-[#0D9488] tabular-nums">
                        {Math.round(p.asking_price_per_sqm_egp).toLocaleString()} EGP/m²
                      </p>
                    </div>
                  </div>

                  <div className="mt-3 grid grid-cols-3 gap-2 text-[11px] text-slate-600">
                    <div className="flex items-center gap-1">
                      <Maximize2 className="h-3.5 w-3.5 text-slate-400" />
                      <span className="font-medium tabular-nums">{p.area_sqm} m²</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <BedDouble className="h-3.5 w-3.5 text-slate-400" />
                      <span className="font-medium tabular-nums">{p.bedrooms} Beds</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <Bath className="h-3.5 w-3.5 text-slate-400" />
                      <span className="font-medium tabular-nums">{p.bathrooms} Baths</span>
                    </div>
                  </div>

                  <div className="mt-2.5 flex items-center justify-between text-[11px]">
                    <span className="text-slate-500">
                      Finishing: <strong className="text-slate-700">{p.finishing_level || 'Unspecified'}</strong>
                    </span>
                    {analyzed ? (
                      <RecommendationBadge decision={analyzed.decision} size="sm" />
                    ) : (
                      <RiskBadge level="Pending" />
                    )}
                  </div>

                  <div className="mt-auto pt-4 flex gap-2">
                    <button
                      type="button"
                      disabled={evaluatingId === p.property_id}
                      onClick={() =>
                        analyzed
                          ? navigate(`/report/${analyzed.analysis_id}`)
                          : handleEvaluateListing(p.property_id)
                      }
                      className="flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-[#101B2D] px-3 py-2 text-xs font-semibold text-white transition hover:bg-[#0D9488] disabled:opacity-50"
                    >
                      {evaluatingId === p.property_id ? (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          Evaluating...
                        </>
                      ) : (
                        <>
                          <Play className="h-3.5 w-3.5" />
                          {analyzed ? 'View Report' : 'Evaluate Investment'}
                        </>
                      )}
                    </button>

                    <button
                      type="button"
                      onClick={() => toggleCompare(p.property_id)}
                      className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-2 text-xs font-semibold transition ${
                        isSelected
                          ? 'border-[#0D9488] bg-teal-50 text-[#0D9488]'
                          : 'border-slate-300 text-slate-700 hover:bg-slate-50'
                      }`}
                      title="Select for side-by-side comparison"
                    >
                      {isSelected ? <Check className="h-3.5 w-3.5" /> : <GitCompareArrows className="h-3.5 w-3.5" />}
                      Compare
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Pagination */}
      <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-600">
        <span>
          Page <strong className="text-[#101B2D]">{page}</strong> of{' '}
          <strong className="text-[#101B2D]">{totalPages.toLocaleString()}</strong> ({totalServer.toLocaleString()} total properties)
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 font-semibold text-[#101B2D] hover:bg-slate-50 disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            Previous
          </button>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 font-semibold text-[#101B2D] hover:bg-slate-50 disabled:opacity-40"
          >
            Next
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Floating Comparison Bar */}
      {compareIds.length > 0 && (
        <div className="fixed bottom-4 left-1/2 z-40 flex -translate-x-1/2 items-center gap-4 rounded-xl border border-slate-700 bg-[#101B2D] px-5 py-3 text-white shadow-xl">
          <span className="text-xs font-semibold">
            {compareIds.length} {compareIds.length === 1 ? 'property' : 'properties'} selected ({compareIds.join(', ')})
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setCompareIds([])}
              className="rounded-md px-2.5 py-1 text-xs text-slate-300 hover:bg-white/10"
            >
              Clear
            </button>
            <button
              type="button"
              disabled={compareIds.length < 2 || comparing}
              onClick={handleCompareSelected}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#0D9488] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-teal-600 disabled:opacity-50"
            >
              {comparing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <GitCompareArrows className="h-3.5 w-3.5" />}
              {comparing ? 'Evaluating...' : 'Compare Side-by-Side'}
            </button>
          </div>
        </div>
      )}

      {/* Custom Property Valuation Drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/50 backdrop-blur-[1px]" role="dialog" aria-modal="true" aria-labelledby="custom-val-title">
          <div className="flex h-full w-full max-w-xl flex-col bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4 bg-[#101B2D] text-white">
              <div>
                <h2 id="custom-val-title" className="text-base font-bold">
                  Custom Property Valuation
                </h2>
                <p className="text-xs text-slate-300">Enter property details to generate a full investment report</p>
              </div>
              <button
                type="button"
                onClick={() => setDrawerOpen(false)}
                className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
                aria-label="Close valuation drawer"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleCustomSubmit} className="flex-1 overflow-y-auto p-6 space-y-4">
              {customError && <ErrorBanner title="Invalid Input" message={customError} />}

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="c-city" className="block text-xs font-semibold text-slate-700">
                    City *
                  </label>
                  <select
                    id="c-city"
                    value={customCity}
                    onChange={(e) => setCustomCity(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    {CITIES.filter((c) => c !== 'All').map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="c-loc" className="block text-xs font-semibold text-slate-700">
                    District / Compound *
                  </label>
                  <input
                    id="c-loc"
                    type="text"
                    required
                    value={customLocation}
                    onChange={(e) => setCustomLocation(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label htmlFor="c-type" className="block text-xs font-semibold text-slate-700">
                    Property Type
                  </label>
                  <select
                    id="c-type"
                    value={customType}
                    onChange={(e) => setCustomType(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    {PROPERTY_TYPES.filter((t) => t !== 'All').map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="c-area" className="block text-xs font-semibold text-slate-700">
                    Area (m²) *
                  </label>
                  <input
                    id="c-area"
                    type="number"
                    min={15}
                    required
                    value={customArea}
                    onChange={(e) => setCustomArea(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label htmlFor="c-beds" className="block text-xs font-semibold text-slate-700">
                    Bedrooms
                  </label>
                  <input
                    id="c-beds"
                    type="number"
                    min={0}
                    value={customBeds}
                    onChange={(e) => setCustomBeds(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label htmlFor="c-baths" className="block text-xs font-semibold text-slate-700">
                    Bathrooms
                  </label>
                  <input
                    id="c-baths"
                    type="number"
                    min={0}
                    value={customBaths}
                    onChange={(e) => setCustomBaths(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label htmlFor="c-price" className="block text-xs font-semibold text-slate-700">
                    Asking Price (EGP) *
                  </label>
                  <input
                    id="c-price"
                    type="number"
                    min={100000}
                    step="10000"
                    required
                    value={customPrice}
                    onChange={(e) => setCustomPrice(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label htmlFor="c-rent" className="block text-xs font-semibold text-slate-700">
                    Expected Monthly Rent (EGP)
                  </label>
                  <input
                    id="c-rent"
                    type="number"
                    min={0}
                    placeholder="Auto-estimated if blank"
                    value={customRent}
                    onChange={(e) => setCustomRent(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label htmlFor="c-fin" className="block text-xs font-semibold text-slate-700">
                    Finishing Status
                  </label>
                  <select
                    id="c-fin"
                    value={customFinishing}
                    onChange={(e) => setCustomFinishing(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    {['Finished', 'Super Lux', 'Extra Super Lux', 'Lux', 'Semi-Finished', 'Core & Shell', 'Unspecified'].map((f) => (
                      <option key={f} value={f}>
                        {f}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="c-status" className="block text-xs font-semibold text-slate-700">
                    Construction Status
                  </label>
                  <select
                    id="c-status"
                    value={customStatus}
                    onChange={(e) => setCustomStatus(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="ready">Ready to Move</option>
                    <option value="under_construction">Under Construction</option>
                  </select>
                </div>
              </div>

              <fieldset className="rounded-lg border border-slate-200 bg-[#F5F7FA] p-4">
                <legend className="px-2 text-[11px] font-bold uppercase tracking-wider text-slate-600">
                  Financing Terms
                </legend>
                <div className="mt-2 grid grid-cols-3 gap-3">
                  <div>
                    <label htmlFor="c-down" className="block text-[11px] font-semibold text-slate-700">
                      Down (%)
                    </label>
                    <input
                      id="c-down"
                      type="number"
                      min={10}
                      max={100}
                      value={customDownPct}
                      onChange={(e) => setCustomDownPct(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="c-rate" className="block text-[11px] font-semibold text-slate-700">
                      Rate (% / yr)
                    </label>
                    <input
                      id="c-rate"
                      type="number"
                      min={0}
                      max={45}
                      disabled={Number(customDownPct) >= 100}
                      value={customRate}
                      onChange={(e) => setCustomRate(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm disabled:bg-slate-100"
                    />
                  </div>
                  <div>
                    <label htmlFor="c-term" className="block text-[11px] font-semibold text-slate-700">
                      Term (Yrs)
                    </label>
                    <input
                      id="c-term"
                      type="number"
                      min={1}
                      max={25}
                      disabled={Number(customDownPct) >= 100}
                      value={customTerm}
                      onChange={(e) => setCustomTerm(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm disabled:bg-slate-100"
                    />
                  </div>
                </div>
              </fieldset>

              <button
                type="submit"
                disabled={customSubmitting}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#0D9488] px-4 py-3 text-sm font-bold text-white shadow-sm hover:bg-teal-700 disabled:opacity-60"
              >
                {customSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Generating Investment Report...
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4" />
                    Generate Investment Report
                  </>
                )}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
