import { useEffect, useState } from 'react';
import { errMsg } from '../../lib/api';
import { getProfile, updateProfile } from '../../lib/volunteer';
import { ErrorBox, PageTitle, SuccessBox } from '../../components/ui';
import { getPosition } from '../../lib/citizen';

export default function Profile() {
  const [profile, setProfile] = useState(null);
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [skills, setSkills] = useState('');
  const [available, setAvailable] = useState(true);
  const [coords, setCoords] = useState({ latitude: null, longitude: null });
  const [err, setErr] = useState('');
  const [ok, setOk] = useState('');
  const [busy, setBusy] = useState('');

  useEffect(() => {
    getProfile()
      .then((p) => {
        setProfile(p);
        setName(p.name || '');
        setPhone(p.phone || '');
        setSkills((p.skills || []).join(', '));
        setAvailable(!!p.availability);
        setCoords({ latitude: p.latitude ?? null, longitude: p.longitude ?? null });
      })
      .catch((e) => setErr(errMsg(e)));
  }, []);

  const useMyLocation = async () => {
    setBusy('loc');
    setErr('');
    try {
      setCoords(await getPosition());
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy('');
    }
  };

  const save = async (e) => {
    e.preventDefault();
    setBusy('save');
    setErr('');
    setOk('');
    try {
      const body = {
        name: name.trim() || undefined,
        phone: phone.trim(),
        skills: skills
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        availability: available,
      };
      if (coords.latitude != null && coords.longitude != null) {
        body.latitude = Number(coords.latitude);
        body.longitude = Number(coords.longitude);
      }
      const updated = await updateProfile(body);
      setProfile(updated);
      setOk('Profile saved.');
    } catch (x) {
      setErr(errMsg(x));
    } finally {
      setBusy('');
    }
  };

  if (!profile && !err) {
    return <div className="panel h-48 animate-pulse bg-white/50" />;
  }

  return (
    <>
      <PageTitle
        title="My profile"
        sub="Keep your skills and availability current so coordinators match you to the right tasks."
      />

      <form onSubmit={save} className="panel space-y-4">
        <ErrorBox msg={err} />
        <SuccessBox msg={ok} />

        <label className="block text-sm font-bold text-navy">
          Full name
          <input className="field mt-1" value={name} onChange={(e) => setName(e.target.value)} required />
        </label>

        <label className="block text-sm font-bold text-navy">
          Phone <span className="font-normal text-navy/55">(optional)</span>
          <input
            className="field mt-1"
            type="tel"
            placeholder="+92 300 0000000"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
          />
        </label>

        <label className="block text-sm font-bold text-navy">
          Skills <span className="font-normal text-navy/55">(comma separated)</span>
          <input
            className="field mt-1"
            placeholder="first_aid, triage, search_rescue"
            value={skills}
            onChange={(e) => setSkills(e.target.value)}
          />
        </label>

        <div className="flex items-center justify-between rounded-xl border border-navy/15 bg-cream/50 px-4 py-3">
          <div>
            <p className="text-sm font-bold text-navy">Available for assignments</p>
            <p className="text-xs text-navy/60">Turn off when you are not able to respond right now.</p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={available}
            onClick={() => setAvailable((v) => !v)}
            className={`relative h-7 w-12 rounded-full transition-colors ${
              available ? 'bg-emerald-500' : 'bg-navy/25'
            }`}
          >
            <span
              className={`absolute top-1 h-5 w-5 rounded-full bg-white shadow transition-all ${
                available ? 'left-6' : 'left-1'
              }`}
            />
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button type="button" className="btn-ghost" onClick={useMyLocation} disabled={busy === 'loc'}>
            {busy === 'loc'
              ? 'Finding you…'
              : coords.latitude != null
                ? 'Location set ✓'
                : 'Use my current location'}
          </button>
          <span className="text-xs text-navy/60">
            {coords.latitude != null
              ? `Base: ${Number(coords.latitude).toFixed(4)}, ${Number(coords.longitude).toFixed(4)}`
              : 'Optional — helps coordinators match nearby tasks.'}
          </span>
        </div>

        <button className="btn-primary w-full" disabled={busy === 'save'}>
          {busy === 'save' ? 'Saving…' : 'Save profile'}
        </button>
      </form>
    </>
  );
}
