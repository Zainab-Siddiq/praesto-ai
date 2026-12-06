import { PRIORITY_LABEL, priorityOf } from '../lib/api';

const STYLE = {
  P1: 'bg-orange-deep text-white shadow-sm shadow-orange-deep/25',
  P2: 'bg-orange text-white shadow-sm shadow-orange/25',
  P3: 'bg-sky text-navy border border-navy/15',
  P4: 'bg-cream-2 text-navy border border-navy/15',
  Unknown: 'border border-dashed border-navy/40 bg-white/60 text-navy',
};

const STATUS_STYLE = {
  new: 'bg-navy text-cream',
  in_review: 'bg-sky text-navy border border-navy/20',
  assigned: 'bg-orange-soft text-orange-deep border border-orange/30',
  in_progress: 'bg-orange text-white',
  resolved: 'bg-emerald-600 text-white',
  closed: 'bg-navy/60 text-cream',
  pending: 'bg-orange-soft text-orange-deep border border-orange/30',
  approved: 'bg-emerald-600 text-white',
  rejected: 'bg-rose-600 text-white',
};

export const PriorityBadge = ({ value }) => {
  const p = priorityOf(value);
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-0.5 text-xs font-bold transition-transform duration-200 ${STYLE[p]}`}>
      {p === 'P1' && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-white" />}
      {p === 'Unknown' ? 'Needs review' : `${p} · ${PRIORITY_LABEL[p]}`}
    </span>
  );
};

export const StatusBadge = ({ value }) => {
  const key = String(value || 'new').toLowerCase();
  const cls = STATUS_STYLE[key] || 'bg-navy text-cream';
  return (
    <span className={`inline-flex items-center rounded-lg px-2.5 py-0.5 text-xs font-bold capitalize ${cls}`}>
      {key.replace(/_/g, ' ')}
    </span>
  );
};

export const ErrorBox = ({ msg }) =>
  msg ? (
    <div role="alert" className="animate-fade-in rounded-xl border border-orange-deep/25 bg-orange-soft/90 px-4 py-3 text-sm font-medium text-orange-deep backdrop-blur-sm">
      {msg}
    </div>
  ) : null;

export const SuccessBox = ({ msg }) =>
  msg ? (
    <div role="status" className="animate-fade-in rounded-xl border border-emerald-500/25 bg-emerald-50/90 px-4 py-3 text-sm font-medium text-emerald-800 backdrop-blur-sm">
      {msg}
    </div>
  ) : null;

export const Empty = ({ children }) => (
  <div className="panel animate-fade-up py-10 text-center text-sm text-navy/70">{children}</div>
);

export const PageTitle = ({ title, sub, right }) => (
  <header className="mb-6 flex flex-wrap items-end justify-between gap-4 animate-fade-up">
    <div>
      <h1 className="text-3xl font-extrabold text-navy sm:text-4xl">{title}</h1>
      {sub && <p className="mt-1.5 text-sm text-navy/70 sm:text-base">{sub}</p>}
    </div>
    {right && <div className="shrink-0">{right}</div>}
  </header>
);
