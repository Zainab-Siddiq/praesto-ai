import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { asList, errMsg } from '../../lib/api';
import { listAssignments, STAGE_LABEL } from '../../lib/volunteer';
import { Empty, ErrorBox, PageTitle, PriorityBadge, StatusBadge } from '../../components/ui';
import { pretty } from '../../lib/citizen';

const StageChip = ({ stage }) => {
  if (!stage) {
    return (
      <span className="rounded-lg border border-dashed border-navy/35 bg-white/60 px-2.5 py-0.5 text-xs font-bold text-navy/70">
        Awaiting your response
      </span>
    );
  }
  const done = stage === 'completed';
  const declined = stage === 'declined';
  return (
    <span
      className={`rounded-lg px-2.5 py-0.5 text-xs font-bold ${
        done
          ? 'bg-emerald-600 text-white'
          : declined
            ? 'bg-rose-600 text-white'
            : 'bg-orange text-white'
      }`}
    >
      {STAGE_LABEL[stage] || pretty(stage)}
    </span>
  );
};

export default function Assignments() {
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState('');

  const load = () => {
    setErr('');
    listAssignments()
      .then((d) => setRows(asList(d)))
      .catch((e) => setErr(errMsg(e)));
  };

  useEffect(() => {
    load();
  }, []);

  const active = (rows || []).filter((a) => a.status !== 'completed');
  const done = (rows || []).filter((a) => a.status === 'completed');

  return (
    <>
      <PageTitle
        title="My assignments"
        sub="Tasks a coordinator has approved for you. Accept one, keep your status updated, and mark it complete when done."
        right={
          <button type="button" onClick={load} className="btn-ghost">
            ↻ Refresh
          </button>
        }
      />

      <ErrorBox msg={err} />

      {!rows && !err && (
        <div className="space-y-3">
          {[1, 2].map((n) => (
            <div key={n} className="panel h-24 animate-pulse bg-white/50" />
          ))}
        </div>
      )}

      {rows && !rows.length && (
        <Empty>
          You have no assignments yet. When a coordinator approves a task for you, it will appear here.
        </Empty>
      )}

      {active.length > 0 && (
        <ul className="space-y-3">
          {active.map((a, idx) => (
            <li key={a.id} className="animate-fade-up" style={{ animationDelay: `${Math.min(idx * 50, 250)}ms` }}>
              <Link to={`/volunteer/assignment/${a.id}`} className="interactive-card block">
                <div className="flex flex-wrap items-center gap-2">
                  <PriorityBadge value={a.case?.priority} />
                  <StageChip stage={a.current_stage} />
                  <span className="text-sm font-bold text-navy">
                    {a.case?.category ? pretty(a.case.category) : 'Emergency task'}
                  </span>
                  {a.case?.people_affected != null && (
                    <span className="rounded-md bg-cream-2 px-2 py-0.5 text-xs font-medium text-navy/80">
                      {a.case.people_affected} affected
                    </span>
                  )}
                  <span className="ml-auto font-mono text-xs font-semibold text-navy/60">
                    {a.case?.case_code || `Case #${a.case_id}`}
                  </span>
                </div>
                <p className="mt-2.5 line-clamp-2 text-sm text-navy/80">
                  {a.case?.description || 'Open to see the task details.'}
                </p>
                {a.resource?.name && (
                  <p className="mt-2 text-xs font-medium text-navy/70">
                    Supplies: {a.resource.name}
                    {a.quantity ? ` ×${a.quantity}` : ''}
                    {a.case?.location_shared ? ' · location shared' : ''}
                  </p>
                )}
              </Link>
            </li>
          ))}
        </ul>
      )}

      {done.length > 0 && (
        <section className="mt-8">
          <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-navy/55">Completed</h2>
          <ul className="space-y-2.5">
            {done.map((a) => (
              <li key={a.id}>
                <Link
                  to={`/volunteer/assignment/${a.id}`}
                  className="panel flex flex-wrap items-center gap-2 !py-3 opacity-80 transition hover:opacity-100"
                >
                  <StatusBadge value={a.status} />
                  <span className="text-sm font-bold text-navy">
                    {a.case?.category ? pretty(a.case.category) : 'Emergency task'}
                  </span>
                  <span className="ml-auto font-mono text-xs font-semibold text-navy/60">
                    {a.case?.case_code || `Case #${a.case_id}`}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
