import React, { useEffect, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  Building2,
  Compass,
  FileText,
  GitCompareArrows,
  Globe2,
  LayoutDashboard,
  Menu,
  Settings,
  ShieldAlert,
  X,
} from 'lucide-react';
import { api } from '../services/api';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/explore', label: 'Explore Properties', icon: Compass },
  { to: '/compare', label: 'Compare Investments', icon: GitCompareArrows },
  { to: '/market', label: 'Market Insights', icon: Globe2 },
  { to: '/risk', label: 'Risk Analysis', icon: ShieldAlert },
  { to: '/reports', label: 'Investment Reports', icon: FileText },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function BrandLogo() {
  return (
    <div className="flex items-center gap-3">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-[#C5A46D]/40 bg-[#172640]">
        <Building2 className="h-5 w-5 text-[#C5A46D]" />
      </div>
      <div className="min-w-0">
        <div className="flex items-center gap-1.5">
          <span className="text-sm font-bold tracking-tight text-white">EgyptProp</span>
          <span className="rounded bg-[#0D9488]/20 px-1.5 py-0.5 text-[10px] font-semibold tracking-wider text-teal-300 border border-[#0D9488]/40">
            IQ
          </span>
        </div>
        <p className="truncate text-[11px] text-slate-400">Real Estate Intelligence</p>
      </div>
    </div>
  );
}

export function Layout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [totalProperties, setTotalProperties] = useState<number | null>(null);

  useEffect(() => {
    api
      .getHealth()
      .then((h) => setTotalProperties(h.dataset_records))
      .catch(() => setTotalProperties(null));
  }, []);

  return (
    <div className="flex min-h-screen bg-[#F5F7FA] text-[#101B2D]">
      {/* Deep Navy Investor Sidebar */}
      <aside className="no-print hidden w-64 shrink-0 flex-col border-r border-slate-800/40 bg-[#101B2D] text-white lg:flex">
        <div className="border-b border-white/10 px-5 py-4">
          <BrandLogo />
        </div>

        <nav className="flex-1 space-y-1 px-3 py-5" aria-label="Primary Navigation">
          <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-400">
            Investment Suite
          </p>
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-[13px] font-medium transition ${
                  isActive
                    ? 'bg-[#0D9488] text-white shadow-sm'
                    : 'text-slate-300 hover:bg-white/8 hover:text-white'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-white/10 p-4">
          <div className="rounded-lg border border-white/10 bg-white/[0.04] p-3">
            <p className="text-[11px] font-semibold text-slate-200">Egypt Market Coverage</p>
            <p className="mt-1 text-xs font-bold text-teal-300 tabular-nums">
              {totalProperties !== null ? `${totalProperties.toLocaleString()} Properties` : 'Connecting...'}
            </p>
            <p className="mt-1 text-[10px] text-slate-400">
              Updated market snapshots & verified valuation coverage
            </p>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="no-print sticky top-0 z-30 flex h-14 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur lg:px-7">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-lg border border-slate-200 p-1.5 text-slate-700 hover:bg-slate-100 lg:hidden"
              aria-label="Toggle navigation menu"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold tracking-tight text-[#101B2D] sm:text-sm">
                EgyptProp Intelligence
              </span>
              <span className="hidden text-slate-300 sm:inline">|</span>
              <span className="hidden text-xs font-medium text-slate-500 sm:inline">
                Real Estate Investment Analytics & Advisory
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <NavLink
              to="/explore"
              className="rounded-lg bg-[#101B2D] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-[#0D9488]"
            >
              Evaluate Property
            </NavLink>
          </div>
        </header>

        {/* Mobile Nav Drawer */}
        {mobileOpen && (
          <div className="no-print border-b border-slate-800 bg-[#101B2D] px-4 py-3 text-white lg:hidden">
            <nav className="grid grid-cols-1 gap-1 sm:grid-cols-2" aria-label="Mobile Navigation">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/'}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium ${
                      isActive ? 'bg-[#0D9488] text-white' : 'text-slate-300 hover:bg-white/10'
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
          </div>
        )}

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
