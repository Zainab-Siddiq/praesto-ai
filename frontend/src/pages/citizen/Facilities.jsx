import { useEffect, useState } from 'react';
import api, { asList, errMsg } from '../../lib/api';
import { Empty, ErrorBox, PageTitle } from '../../components/ui';
import FacilitiesMap from '../../components/citizen/FacilitiesMap';
import { getPosition, pretty } from '../../lib/citizen';

export default function Facilities() {
  const [items, setItems] = useState(null);
  const [me, setMe] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const params = me ? { lat: me.latitude, lng: me.longitude } : {};
    api.get('/api/facilities/nearby', { params }).then((r) => setItems(asList(r.data))).catch((e) => setErr(errMsg(e)));
  }, [me]);

  const locate = async () => {
    setBusy(true); setErr('');
    try { setMe(await getPosition()); } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };

  return (
    <>
      <PageTitle title="Nearby help" sub="Verified hospitals, shelters and rescue posts from our reference directory." />
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <button className="btn-primary" onClick={locate} disabled={busy}>{busy ? 'Finding you…' : me ? 'Update my location' : 'Use my location'}</button>
        <span className="text-xs text-navy/60">Allow location access to sort by distance.</span>
      </div>
      <ErrorBox msg={err} />
      {!items && !err && <p>Loading facilities…</p>}
      {items && !items.length && <Empty>No facilities found.</Empty>}
      {items && items.length > 0 && (
        <div className="space-y-4">
          <FacilitiesMap facilities={items} me={me} />
          <ul className="space-y-3">
            {items.map((f) => (
              <li key={f.id} className="panel">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-bold">{f.name}</h2>
                  <span className="rounded-md bg-sky px-2 py-0.5 text-xs font-bold text-navy">{pretty(f.type)}</span>
                  {f.distance_km != null && <span className="ml-auto text-sm font-bold">{f.distance_km} km</span>}
                </div>
                <p className="mt-1 text-sm">{f.address}</p>
                {f.phone && <p className="mt-1 text-sm"><a className="font-bold underline" href={`tel:${f.phone}`}>{f.phone}</a></p>}
              </li>
            ))}
          </ul>
          <p className="text-xs text-navy/60">{items[0]?.disclaimer}</p>
        </div>
      )}
    </>
  );
}
