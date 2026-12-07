import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import api, { asList, errMsg, priorityOf } from '../../lib/api';
import CaseMap from '../../components/CaseMap';
import { ErrorBox, PriorityBadge, StatusBadge } from '../../components/ui';
import UrgentBanner from '../../components/citizen/UrgentBanner';
import { fmtDate, pretty } from '../../lib/citizen';

export default function MyCase() {
  const { id } = useParams();
  const [c, setC] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [consent, setConsent] = useState(false);
  const [withLoc, setWithLoc] = useState(false);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(() =>
    Promise.all([api.get(`/api/emergency/${id}`), api.get(`/api/emergency/${id}/timeline`)])
      .then(([a, t]) => { setC(a.data); setTimeline(asList(t.data)); })
      .catch((e) => setErr(errMsg(e))), [id]);

  useEffect(() => {
    load();
    const t = setInterval(load, 15000); // pick up coordinator updates
    return () => clearInterval(t);
  }, [load]);

  const share = async () => {
    setBusy(true); setErr('');
    try {
      await api.post(`/api/emergency/${id}/share`, { consent_given: true, share_location: withLoc });
      await load();
    } catch (e) { setErr(errMsg(e)); } finally { setBusy(false); }
  };

  if (!c) return err ? <ErrorBox msg={err} /> : <p>Loading your case…</p>;
  const loc = (c.locations || []).find((l) => Number.isFinite(l.latitude) && Number.isFinite(l.longitude));
  const hasLoc = (c.locations || []).length > 0;

  return (
    <>
      <Link to="/citizen/cases" className="text-sm font-bold text-navy underline">← My cases</Link>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <h1 className="mr-2 text-3xl font-extrabold text-navy">Case {c.case_code}</h1>
        <PriorityBadge value={c.priority} /><StatusBadge value={c.status} />
      </div>
      <div className="mt-4 space-y-4">
        {priorityOf(c.priority) === 'P1' && <UrgentBanner />}
        <ErrorBox msg={err} />

        <section className="panel">
          <h2 className="text-lg font-bold">{c.category ? pretty(c.category) : 'Uncategorised'}</h2>
          <p className="mt-2 text-sm">{c.description}</p>
          <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
            {c.people_affected != null && <div><dt className="font-bold">People affected</dt><dd>{c.people_affected}</dd></div>}
            {c.locations?.[0]?.address && <div><dt className="font-bold">Address</dt><dd>{c.locations[0].address}</dd></div>}
          </dl>
        </section>

        {loc && <CaseMap lat={loc.latitude} lng={loc.longitude} label={`Case ${c.case_code}`} />}

        <section className="panel">
          <h2 className="text-lg font-bold">Share with relief coordinators</h2>
          {c.is_shared ? (
            <p className="mt-2 rounded-lg bg-sky px-3 py-2 text-sm font-bold text-navy">
              ✓ Shared. Coordinators can now see this case and will review it.
            </p>
          ) : (
            <>
              <p className="mt-1 text-sm text-navy/70">Coordinators cannot see your case until you agree. You can create the case without sharing it.</p>
              <label className="mt-3 flex items-start gap-2 text-sm font-bold">
                <input type="checkbox" className="mt-1" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
                I agree to share this case with relief coordinators.
              </label>
              {hasLoc && (
                <label className="mt-2 flex items-start gap-2 text-sm">
                  <input type="checkbox" className="mt-1" checked={withLoc} onChange={(e) => setWithLoc(e.target.checked)} />
                  Also share the location I added.
                </label>
              )}
              <button className="btn-primary mt-4" disabled={!consent || busy} onClick={share}>{busy ? 'Sharing…' : 'Share with coordinators'}</button>
            </>
          )}
        </section>

        <section className="panel">
          <h2 className="text-lg font-bold">What has happened so far</h2>
          {!timeline.length ? <p className="mt-2 text-sm">No events yet.</p> : (
            <ol className="mt-3 space-y-3 border-l-2 border-orange pl-4">
              {timeline.map((t, i) => (
                <li key={t.id ?? i}>
                  <p className="text-sm font-bold">{pretty(t.event_type)}</p>
                  {t.description && <p className="text-sm text-navy/80">{t.description}</p>}
                  <p className="text-xs text-navy/60">{fmtDate(t.created_at)}</p>
                </li>
              ))}
            </ol>
          )}
        </section>
      </div>
    </>
  );
}
