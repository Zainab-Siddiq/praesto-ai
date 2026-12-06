import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { asList, errMsg, priorityOf, PRIORITIES } from '../../lib/api';
import { Empty, ErrorBox, PageTitle, PriorityBadge, StatusBadge } from '../../components/ui';

export const STATUSES = ['new', 'in_review', 'assigned', 'in_progress', 'resolved', 'closed'];

export default function Dashboard() {
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState('');
  const [status, setStatus] = useState('');
  const [priority, setPriority] = useState('');
  const [query, setQuery] = useState('');

  const load = () => {
    setErr('');
    api.get('/api/requests')
      .then((r) => setRows(asList(r.data)))
      .catch((e) => setErr(errMsg(e)));
  };

  useEffect(() => { load(); }, []);

  const stats = useMemo(() => {
    const list = rows || [];
    return {
      total: list.length,
      critical: list.filter((r) => priorityOf(r.priority) === 'P1').length,
      active: list.filter((r) => ['new', 'in_review', 'assigned', 'in_progress'].includes(r.status)).length,
      resolved: list.filter((r) => ['resolved', 'closed'].includes(r.status)).length,
    };
  }, [rows]);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (rows || [])
      .filter((r) => !status || r.status === status)
      .filter((r) => !priority || priorityOf(r.priority) === priority)
      .filter((r) => !q || `${r.case_code || ''} ${r.category || ''} ${r.description || ''}`.toLowerCase().includes(q))
      .sort((a, b) => PRIORITIES.indexOf(priorityOf(a.priority)) - PRIORITIES.indexOf(priorityOf(b.priority)));
  }, [rows, status, priority, query]);

  return (
    <>
      <PageTitle
        title="Shared requests"
        sub="Cases citizens explicitly consented to share with coordinators, sorted most urgent first."
        right={
          <button type="button" onClick={load} className="btn-ghost">
            ↻ Refresh
          </button>
        }
      />

      {rows && (
        <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4 animate-fade-up">
          <button type="button" onClick={() => { setStatus(''); setPriority(''); }} className="interactive-card text-left">
            <p className="text-xs font-bold uppercase tracking-wider text-navy/60">Total shared</p>
            <p className="mt-1 font-display text-3xl font-extrabold text-navy">{stats.total}</p>
          </button>
          <button type="button" onClick={() => setPriority(priority === 'P1' ? '' : 'P1')} className="interactive-card text-left">
            <p className="text-xs font-bold uppercase tracking-wider text-orange-deep">Critical (P1)</p>
            <p className="mt-1 font-display text-3xl font-extrabold text-orange-deep">{stats.critical}</p>
          </button>
          <div className="panel">
            <p className="text-xs font-bold uppercase tracking-wider text-navy/60">Active</p>
            <p className="mt-1 font-display text-3xl font-extrabold text-orange">{stats.active}</p>
          </div>
          <div className="panel">
            <p className="text-xs font-bold uppercase tracking-wider text-navy/60">Resolved</p>
            <p className="mt-1 font-display text-3xl font-extrabold text-emerald-700">{stats.resolved}</p>
          </div>
        </div>
      )}

      <div className="panel mb-5 flex flex-wrap items-center gap-3 !p-3.5 animate-fade-up">
        <input
          type="search"
          aria-label="Search cases"
          placeholder="Search case code, category, or description…"
          className="field min-w-[200px] flex-1"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <select aria-label="Filter by status" className="field !w-auto" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>{s.replace('_', ' ')}</option>
          ))}
        </select>
        <select aria-label="Filter by priority" className="field !w-auto" value={priority} onChange={(e) => setPriority(e.target.value)}>
          <option value="">All priorities</option>
          {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
        </select>
      </div>

      <ErrorBox msg={err} />
      {!rows && !err && (
        <div className="space-y-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="panel h-24 animate-pulse bg-white/50" />
          ))}
        </div>
      )}
      {rows && !shown.length && <Empty>No shared requests match these filters.</Empty>}

      <ul className="space-y-3">
        {shown.map((r, idx) => (
          <li key={r.id} className="animate-fade-up" style={{ animationDelay: `${Math.min(idx * 40, 240)}ms` }}>
            <Link to={`/coordinator/cases/${r.id}`} className="interactive-card block">
              <div className="flex flex-wrap items-center gap-2">
                <PriorityBadge value={r.priority} />
                <StatusBadge value={r.status} />
                <span className="text-sm font-bold text-navy">{r.category || 'Uncategorised'}</span>
                {r.people_affected != null && (
                  <span className="rounded-md bg-cream-2 px-2 py-0.5 text-xs font-medium text-navy/80">
                    {r.people_affected} affected
                  </span>
                )}
                <span className="ml-auto font-mono text-xs font-semibold text-navy/60">
                  {r.case_code || `Case #${r.id}`}
                </span>
              </div>
              <p className="mt-2.5 line-clamp-2 text-sm text-navy/80">{r.description || r.message || 'No description.'}</p>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
