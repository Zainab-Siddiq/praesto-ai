import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import api, { asList, errMsg } from '../../lib/api';
import CaseMap from '../../components/CaseMap';
import { ErrorBox, PriorityBadge, StatusBadge, SuccessBox } from '../../components/ui';
import { STATUSES } from './Dashboard';

const extractCoords = (c) => {
  if (!c) return null;
  const locs = Array.isArray(c.locations) ? c.locations : c.location ? [c.location] : [];
  for (const l of locs) {
    if (l && typeof l === 'object') {
      const lat = Number(l.latitude ?? l.lat);
      const lng = Number(l.longitude ?? l.lng ?? l.lon);
      if (Number.isFinite(lat) && Number.isFinite(lng) && (lat !== 0 || lng !== 0)) {
        return { lat, lng, address: l.address, shared_by_user: l.shared_by_user };
      }
    }
  }
  return null;
};

const extractAddress = (c) => {
  if (!c) return '';
  if (Array.isArray(c.locations)) {
    const withAddr = c.locations.find((l) => l?.address);
    if (withAddr) return withAddr.address;
  }
  return c.address || (typeof c.location === 'string' ? c.location : '');
};

export default function CaseDetail() {
  const { id } = useParams();
  const [c, setC] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [err, setErr] = useState('');
  const [ok, setOk] = useState('');
  const [busy, setBusy] = useState('');

  const load = useCallback(
    () =>
      Promise.all([api.get(`/api/emergency/${id}`), api.get(`/api/emergency/${id}/timeline`)])
        .then(([a, t]) => {
          setC(a.data);
          setTimeline(asList(t.data));
        })
        .catch((e) => setErr(errMsg(e))),
    [id],
  );

  useEffect(() => {
    load();
  }, [load]);

  const run = async (key, fn) => {
    setBusy(key);
    setErr('');
    setOk('');
    try {
      await fn();
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setBusy('');
    }
  };

  const setStatus = (s) =>
    run('status', async () => {
      const res = await api.patch(`/api/requests/${id}/status`, { status: s });
      setC(res.data);
      setOk(`Case status updated to "${s.replace(/_/g, ' ')}".`);
      await load();
    });

  const suggest = () =>
    run('suggest', async () => {
      const r = await api.post('/api/assignments/suggest', { case_id: Number(id) });
      const list = asList(r.data);
      setSuggestions(list);
      setOk(r.data?.note || `Generated ${list.length} pending assignment suggestion(s).`);
      await load();
    });

  const approve = (a) =>
    run(`ap${a.id}`, async () => {
      const r = await api.post(`/api/assignments/${a.id}/approve`);
      const updated = r.data?.assignment;
      if (updated) {
        setSuggestions((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      }
      const rem = r.data?.remaining_available_quantity;
      setOk(
        (r.data?.message || 'Assignment approved.') +
          (rem != null ? ` Remaining stock: ${rem}.` : ''),
      );
      await load();
    });

  // Merge rich suggestion objects with persisted case.assignments
  const mergedAssignments = useMemo(() => {
    const map = new Map();
    for (const a of c?.assignments || []) map.set(a.id, a);
    for (const s of suggestions) map.set(s.id, { ...map.get(s.id), ...s });
    return Array.from(map.values()).sort((a, b) => a.id - b.id);
  }, [c?.assignments, suggestions]);

  if (!c) {
    return err ? (
      <ErrorBox msg={err} />
    ) : (
      <div className="space-y-4">
        <div className="panel h-20 animate-pulse bg-white/50" />
        <div className="panel h-40 animate-pulse bg-white/50" />
      </div>
    );
  }

  const pos = extractCoords(c);
  const address = extractAddress(c);
  const details = c.incident_details;

  return (
    <div className="animate-fade-up">
      <Link to="/coordinator" className="inline-flex items-center gap-1.5 text-sm font-bold text-navy transition hover:text-orange">
        ← All shared requests
      </Link>

      <div className="mt-3 flex flex-wrap items-center gap-2.5">
        <h1 className="mr-1 font-display text-3xl font-extrabold text-navy">
          {c.case_code || `Case #${id}`}
        </h1>
        <PriorityBadge value={c.priority} />
        <StatusBadge value={c.status} />
      </div>

      <div className="mt-5 space-y-5">
        {(c.immediate_action_required || c.priority === 'P1') && (
          <div role="alert" className="rounded-2xl border border-orange-deep/30 bg-orange-deep p-5 text-white shadow-lg shadow-orange-deep/20">
            <p className="font-display text-lg font-extrabold">Immediate action required</p>
            <p className="mt-1 text-sm text-white/90">
              {c.urgent_guidance || c.safety_guidance || 'This case is flagged as critical (P1). Prioritize coordinator review and emergency response.'}
            </p>
          </div>
        )}

        <ErrorBox msg={err} />
        <SuccessBox msg={ok} />

        <section className="panel">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-bold text-navy">{c.category || 'Uncategorised emergency'}</h2>
            <span className="text-xs text-navy/60">
              Created {c.created_at ? new Date(c.created_at).toLocaleString() : '—'}
            </span>
          </div>
          <p className="mt-2.5 text-sm leading-relaxed text-ink/90">{c.description || c.message}</p>

          <dl className="mt-4 grid gap-3 border-t border-navy/10 pt-4 text-sm sm:grid-cols-3">
            {c.people_affected != null && (
              <div>
                <dt className="text-xs font-bold uppercase tracking-wider text-navy/60">People affected</dt>
                <dd className="mt-0.5 font-bold text-navy">{String(c.people_affected)}</dd>
              </div>
            )}
            {address && (
              <div className="sm:col-span-2">
                <dt className="text-xs font-bold uppercase tracking-wider text-navy/60">Location address</dt>
                <dd className="mt-0.5 font-medium text-navy">{address}</dd>
              </div>
            )}
          </dl>

          {details && (
            <div className="mt-4 rounded-xl border border-navy/10 bg-cream/60 p-4">
              <p className="mb-2 text-xs font-bold uppercase tracking-wider text-navy/60">Incident &amp; Medical Details</p>
              <div className="grid gap-2 text-sm sm:grid-cols-3">
                {details.age != null && <p><span className="font-bold">Age:</span> {details.age}</p>}
                {details.relationship && <p><span className="font-bold">Relationship:</span> {details.relationship}</p>}
                {details.injury && <p><span className="font-bold">Injury:</span> {details.injury}</p>}
                {details.conscious != null && <p><span className="font-bold">Conscious:</span> {details.conscious ? 'Yes' : 'No'}</p>}
                {details.breathing != null && <p><span className="font-bold">Breathing:</span> {details.breathing ? 'Yes' : 'No'}</p>}
                {details.bleeding != null && <p><span className="font-bold">Bleeding:</span> {details.bleeding ? 'Yes' : 'No'}</p>}
                {details.additional_information && (
                  <p className="sm:col-span-3"><span className="font-bold">Notes:</span> {details.additional_information}</p>
                )}
              </div>
            </div>
          )}
        </section>

        {pos && (
          <section className="panel !p-3">
            <CaseMap lat={pos.lat} lng={pos.lng} label={pos.address || c.case_code || `Case #${id}`} />
          </section>
        )}

        <section className="panel">
          <h2 className="text-lg font-bold text-navy">Update case status</h2>
          <p className="mt-0.5 text-xs text-navy/60">Deterministic status transition — logged to the audit timeline.</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {STATUSES.map((s) => (
              <button
                key={s}
                type="button"
                disabled={busy === 'status' || c.status === s}
                onClick={() => setStatus(s)}
                className={c.status === s ? 'btn-navy capitalize' : 'btn-ghost capitalize'}
              >
                {s.replace(/_/g, ' ')}
              </button>
            ))}
          </div>
        </section>

        <section className="panel">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-navy">AI assignment recommendations</h2>
              <p className="mt-0.5 text-xs text-navy/70">
                The AI only recommends. Every resource &amp; volunteer assignment requires human coordinator approval.
              </p>
            </div>
            <button
              type="button"
              className="btn-primary"
              onClick={suggest}
              disabled={busy === 'suggest'}
            >
              {busy === 'suggest' ? 'Analyzing & matching…' : '✦ Suggest Assignments'}
            </button>
          </div>

          {mergedAssignments.length === 0 ? (
            <p className="mt-4 rounded-xl border border-dashed border-navy/20 bg-cream/40 p-4 text-center text-sm text-navy/60">
              No assignments suggested yet. Click “Suggest Assignments” to get AI recommendations.
            </p>
          ) : (
            <ul className="mt-4 space-y-2.5">
              {mergedAssignments.map((a) => (
                <li
                  key={a.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-navy/10 bg-cream/70 p-3.5 transition hover:bg-white"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-navy">
                        {a.resource?.name
                          ? `${a.resource.name} (×${a.quantity})`
                          : a.resource_id
                            ? `Resource #${a.resource_id} (×${a.quantity})`
                            : a.volunteer?.name || `Volunteer #${a.volunteer_id}`}
                      </span>
                      <StatusBadge value={a.status} />
                    </div>
                    <p className="mt-1 text-xs text-navy/70">
                      {a.volunteer?.name && a.resource?.name && `Volunteer: ${a.volunteer.name} · `}
                      {a.resource?.location && `Depot: ${a.resource.location} · `}
                      {a.volunteer?.skills?.length ? `Skills: ${a.volunteer.skills.join(', ')}` : `Assignment #${a.id}`}
                    </p>
                  </div>

                  {a.status === 'pending' ? (
                    <button
                      type="button"
                      className="btn-primary"
                      disabled={busy === `ap${a.id}`}
                      onClick={() => approve(a)}
                    >
                      {busy === `ap${a.id}` ? 'Approving…' : 'Approve'}
                    </button>
                  ) : (
                    <span className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                      ✓ {a.status}
                    </span>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="panel">
          <h2 className="text-lg font-bold text-navy">Audit timeline</h2>
          {!timeline.length ? (
            <p className="mt-2 text-sm text-navy/60">No events recorded yet.</p>
          ) : (
            <ol className="mt-4 space-y-4 border-l-2 border-orange/60 pl-5">
              {timeline.map((t, i) => (
                <li key={t.id ?? i} className="relative">
                  <span className="absolute -left-[25px] top-1.5 h-2.5 w-2.5 rounded-full bg-orange ring-4 ring-cream" />
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-bold capitalize text-navy">
                      {(t.event_type || t.event || t.type || 'event').replace(/_/g, ' ')}
                    </p>
                    {t.created_by && (
                      <span className="rounded-md bg-sky/70 px-2 py-0.5 text-[11px] font-semibold text-navy">
                        {t.created_by}
                      </span>
                    )}
                  </div>
                  {(t.description || t.details) && (
                    <p className="mt-0.5 text-sm text-navy/80">{t.description || t.details}</p>
                  )}
                  <p className="mt-0.5 text-xs text-navy/50">
                    {t.created_at || t.timestamp ? new Date(t.created_at || t.timestamp).toLocaleString() : ''}
                  </p>
                </li>
              ))}
            </ol>
          )}
        </section>
      </div>
    </div>
  );
}
