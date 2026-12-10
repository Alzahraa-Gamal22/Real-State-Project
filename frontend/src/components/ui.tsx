import React from 'react';
import type { ReactNode } from 'react';
import { normalizeVerdict } from '../utils/propertyVisuals';

export function RecommendationBadge({
  decision,
  size = 'md',
}: {
  decision: string;
  size?: 'sm' | 'md' | 'lg';
}) {
  const verdict = normalizeVerdict(decision);
  const styles: Record<string, string> = {
    BUY: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    HOLD: 'bg-amber-50 text-amber-800 border-amber-200',
    AVOID: 'bg-rose-50 text-rose-800 border-rose-200',
  };
  const dots: Record<string, string> = {
    BUY: 'bg-emerald-600',
    HOLD: 'bg-amber-500',
    AVOID: 'bg-rose-600',
  };
  const padding =
    size === 'lg'
      ? 'px-3.5 py-1.5 text-sm font-bold'
      : size === 'sm'
      ? 'px-2 py-0.5 text-[11px] font-semibold'
      : 'px-2.5 py-1 text-xs font-semibold';

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md border tracking-wide uppercase ${styles[verdict]} ${padding}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dots[verdict]}`} />
      {verdict}
    </span>
  );
}

export function RiskBadge({ level }: { level: string }) {
  const styles: Record<string, string> = {
    Low: 'bg-teal-50 text-teal-800 border-teal-200',
    Medium: 'bg-amber-50 text-amber-800 border-amber-200',
    High: 'bg-rose-50 text-rose-800 border-rose-200',
    Critical: 'bg-red-100 text-red-900 border-red-300',
    'Pending Audit': 'bg-slate-100 text-slate-600 border-slate-200',
    Pending: 'bg-slate-100 text-slate-600 border-slate-200',
  };
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-medium ${
        styles[level] || 'bg-slate-100 text-slate-700 border-slate-200'
      }`}
    >
      {level.startsWith('Pending') ? 'Not Evaluated' : `${level} Risk`}
    </span>
  );
}

export function KpiCard({
  title,
  value,
  subtitle,
  icon,
  tone = 'navy',
}: {
  title: string;
  value: string;
  subtitle?: string;
  icon: ReactNode;
  tone?: 'navy' | 'teal' | 'gold' | 'rose' | 'slate';
}) {
  const iconTone: Record<string, string> = {
    navy: 'bg-[#101B2D] text-white border-[#101B2D]',
    teal: 'bg-teal-50 text-[#0D9488] border-teal-100',
    gold: 'bg-amber-50 text-[#9A7B45] border-amber-200/70',
    rose: 'bg-rose-50 text-rose-700 border-rose-100',
    slate: 'bg-slate-100 text-slate-700 border-slate-200',
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-[0_1px_2px_rgba(16,27,45,0.04)] transition hover:border-slate-300">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="mt-1.5 truncate text-lg font-bold tracking-tight text-[#101B2D] tabular-nums sm:text-xl">
            {value}
          </p>
          {subtitle && <p className="mt-1 truncate text-xs text-slate-500">{subtitle}</p>}
        </div>
        <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${iconTone[tone]}`}>
          {icon}
        </div>
      </div>
    </div>
  );
}

export function SectionHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
      <div>
        <h2 className="text-sm font-bold tracking-tight text-[#101B2D] sm:text-base">{title}</h2>
        {subtitle && <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function LoadingState({ message = 'Loading investment data...' }: { message?: string }) {
  return (
    <div className="flex h-64 items-center justify-center rounded-xl border border-slate-200 bg-white">
      <div className="text-center">
        <div className="mx-auto h-7 w-7 animate-spin rounded-full border-[3px] border-[#0D9488] border-t-transparent" />
        <p className="mt-3 text-xs font-medium text-slate-500">{message}</p>
      </div>
    </div>
  );
}

export function ErrorBanner({ title = 'Unable to Load Data', message }: { title?: string; message: string }) {
  return (
    <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-5 text-rose-900">
      <p className="text-sm font-bold">{title}</p>
      <p className="mt-1 text-xs text-rose-700">{message}</p>
    </div>
  );
}
