import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { errMsg } from '../../lib/api';
import {
  acceptAssignment,
  actionsFor,
  completeAssignment,
  declineAssignment,
  getAssignment,
  reportProgress,
  STAGE_LABEL,
} from '../../lib/volunteer';
import CaseMap from '../../components/CaseMap';
import { ErrorBox, PriorityBadge, StatusBadge, SuccessBox } from '../../components/ui';
import { fmtDate, pretty } from '../../lib/citizen';

const ACTION_META = {
  accept: { label: 'Accept task', cls: 'btn-primary' },
  en_route: { label: "I'm en route", cls: 'btn-navy' },
  on_scene: { label: "I've arrived", cls: 'btn-navy' },
  complete: { label: 'Mark complete', cls: 'btn-primary' },
  decline: { label: 'Decline', cls: 'btn-ghost' },
};

export default function AssignmentDetail() {
  const { id } = useParams();
  const [a, setA] = useState(null);
  const [note, setNote] = useState('');
  const [err, setErr] = useState('');
  const [ok, setOk] = useState('');
  const [busy, setBusy] = useState('');

  const load = useCallback(
    () =>
      getAssignment(id)
        .then((d) => setA(d))
        .catch((e) => setErr(errMsg(e))),
    [id],
  );

  useEffect(() => {
    load();
  }, [load]);

  const act = async (key, fn, successMsg) => {
    setBusy(key);
    setErr('');
    setOk('');
    try {
      const res = await fn();
      if (res?.assignment) setA(res.assignment);
      setOk(res?.message || successMsg);
      setNote('');
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setBusy('');
    }
  };

  const runAction = (action) => {
    const n = note.trim() || undefined;
    switch (action) {
      case 'accept':
        return act('accept', () => acceptAssignment(id, n), 'Assignment accepted.');
      case 'decline':
        return act('decline', () => declineAssignment(id, n), 'Assignment declined.');
      case 'en_route':
        return act('en_route', () => reportProgress(id, 'en_route', n), 'Marked en route.');
      case 'on_scene':
        return act('on_scene', () => reportProgress(id, 'on_scene', n), 'Marked on scene.');
      case 'complete':
        return act('complete', () => completeAssignment(id, n), 'Assignment completed.');
      default:
        return undefined;
    }
  };

  if (!a) {
    return err ? (
      <ErrorBox msg={err} />
    ) : (
      <div className="space-y-4">
        <div className="panel h-20 animate-pulse bg-white/50" />
        <div className="panel h-40 animate-pulse bg-white/50" />
      </div>
    );
  }

  const c = a.case || {};
  const hasCoords =
    c.location_shared && Number.isFinite(Number(c.latitude)) && Number.isFinite(Number(c.longitude));
  const actions = actionsFor(a);
  const isP1 = String(c.priority || '').toUpperCase().includes('P1');

  return (
    <div className="animate-fade-up">
      <Link
        to="/volunteer"
        className="inline-flex items-center gap-1.5 text-sm font-bold text-navy transition hover:text-orange"
      >
        ← All my assignments
      </Link>

      <div className="mt-3 flex flex-wrap items-center gap-2.5">
        <h1 className="mr-1 font-display text-3xl font-extrabold text-navy">
          {c.case_code || `Case #${a.case_id}`}
        </h1>
        <PriorityBadge value={c.priority} />
        <StatusBadge value={a.status} />
        {a.current_stage && (
          <span className="rounded-lg bg-navy px-2.5 py-0.5 text-xs font-bold text-cream">
            {STAGE_LABEL[a.current_stage] || pretty(a.current_stage)}
          </span>
        )}
      </div>

      <div className="mt-5 space-y-5">
        {isP1 && (
          <div
            role="alert"
            className="rounded-2xl border border-orange-deep/30 bg-orange-deep p-5 text-white shadow-lg shadow-orange-deep/20"
          >
            <p className="font-display text-lg font-extrabold">Critical priority (P1)</p>
            <p className="mt-1 text-sm text-white/90">
              This case is flagged as life-threatening. Follow your safety training and coordinator
              guidance. Praesto AI does not dispatch emergency services.
            </p>
          </div>
        )}

        <ErrorBox msg={err} />
        <SuccessBox msg={ok} />

        {/* Task / case summary */}
        <section className="panel">
          <h2 className="text-lg font-bold text-navy">
            {c.category ? pretty(c.category) : 'Emergency task'}
          </h2>
          <p className="mt-2.5 text-sm leading-relaxed text-ink/90">{c.description}</p>

          <dl className="mt-4 grid gap-3 border-t border-navy/10 pt-4 text-sm sm:grid-cols-3">
            {c.people_affected != null && (
              <div>
                <dt className="text-xs font-bold uppercase tracking-wider text-navy/60">People affected</dt>
                <dd className="mt-0.5 font-bold text-navy">{String(c.people_affected)}</dd>
              </div>
            )}
            {a.resource?.name && (
              <div>
                <dt className="text-xs font-bold uppercase tracking-wider text-navy/60">Supplies</dt>
                <dd className="mt-0.5 font-medium text-navy">
                  {a.resource.name}
                  {a.quantity ? ` ×${a.quantity}` : ''}
                </dd>
              </div>
            )}
            <div className={c.address ? 'sm:col-span-3' : ''}>
              <dt className="text-xs font-bold uppercase tracking-wider text-navy/60">Location</dt>
              <dd className="mt-0.5 font-medium text-navy">
                {c.location_shared ? c.address || 'Shared (see map below)' : 'Not shared by the citizen'}
              </dd>
            </div>
          </dl>
        </section>

        {hasCoords && (
          <section className="panel !p-3">
            <CaseMap lat={Number(c.latitude)} lng={Number(c.longitude)} label={c.address || c.case_code} />
          </section>
        )}

        {/* Actions */}
        <section className="panel">
          <h2 className="text-lg font-bold text-navy">Your response</h2>
          {a.status === 'completed' ? (
            <p className="mt-3 rounded-xl border border-emerald-500/30 bg-emerald-50/80 px-4 py-3 text-sm font-medium text-emerald-800">
              ✓ You completed this assignment. Thank you for your service.
            </p>
          ) : (
            <>
              <p className="mt-0.5 text-xs text-navy/60">
                Keep your coordinator updated. Every step is logged to the case audit timeline.
              </p>
              {a.current_stage === 'declined' && (
                <p className="mt-3 rounded-xl border border-rose-500/30 bg-rose-50/80 px-4 py-2.5 text-sm font-medium text-rose-700">
                  You declined this task. You can accept it again, or a coordinator may reassign it.
                </p>
              )}
              <label className="mt-3 block text-sm font-bold text-navy">
                Note <span className="font-normal text-navy/55">(optional)</span>
                <textarea
                  className="field mt-1"
                  rows={2}
                  placeholder="e.g. ETA 10 minutes, bringing the first-aid kit."
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                />
              </label>
              <div className="mt-3 flex flex-wrap gap-2.5">
                {actions.map((action) => {
                  const meta = ACTION_META[action];
                  return (
                    <button
                      key={action}
                      type="button"
                      className={meta.cls}
                      disabled={!!busy}
                      onClick={() => runAction(action)}
                    >
                      {busy === action ? 'Saving…' : meta.label}
                    </button>
                  );
                })}
              </div>
            </>
          )}
        </section>

        {/* Progress history */}
        <section className="panel">
          <h2 className="text-lg font-bold text-navy">Progress history</h2>
          {!a.progress?.length ? (
            <p className="mt-2 text-sm text-navy/60">No steps reported yet.</p>
          ) : (
            <ol className="mt-4 space-y-4 border-l-2 border-orange/60 pl-5">
              {a.progress.map((p, i) => (
                <li key={i} className="relative">
                  <span className="absolute -left-[25px] top-1.5 h-2.5 w-2.5 rounded-full bg-orange ring-4 ring-cream" />
                  <p className="text-sm font-bold text-navy">{STAGE_LABEL[p.stage] || pretty(p.stage)}</p>
                  {p.note && <p className="mt-0.5 text-sm text-navy/80">{p.note}</p>}
                  <p className="mt-0.5 text-xs text-navy/50">{fmtDate(p.created_at)}</p>
                </li>
              ))}
            </ol>
          )}
        </section>
      </div>
    </div>
  );
}
