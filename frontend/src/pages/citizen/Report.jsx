import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api, { errMsg } from '../../lib/api';
import { ErrorBox, PageTitle, PriorityBadge } from '../../components/ui';
import UrgentBanner from '../../components/citizen/UrgentBanner';
import { getPosition, pretty, rememberCase } from '../../lib/citizen';

const show = (v) => (v === true ? 'Yes' : v === false ? 'No' : typeof v === 'object' ? JSON.stringify(v) : String(v));

// Only pass optional incident facts the backend accepts, and only if they have the right type.
const incidentFrom = (facts, extra) => {
  const d = {};
  const f = facts || {};
  if (Number.isInteger(f.age) && f.age >= 0 && f.age <= 130) d.age = f.age;
  ['conscious', 'breathing', 'bleeding'].forEach((k) => { if (typeof f[k] === 'boolean') d[k] = f[k]; });
  ['relationship', 'injury'].forEach((k) => { if (typeof f[k] === 'string' && f[k]) d[k] = f[k]; });
  if (extra.trim()) d.additional_information = extra.trim();
  return Object.keys(d).length ? d : null;
};

export default function Report() {
  const nav = useNavigate();
  const [stage, setStage] = useState('write');
  const [message, setMessage] = useState('');
  const [address, setAddress] = useState('');
  const [coords, setCoords] = useState(null);
  const [result, setResult] = useState(null);
  const [description, setDescription] = useState('');
  const [people, setPeople] = useState('');
  const [extra, setExtra] = useState('');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState('');

  const buildLocation = () => {
    if (!coords && !address.trim()) return null;
    return { latitude: coords?.latitude ?? null, longitude: coords?.longitude ?? null, address: address.trim() || null, shared_by_user: false };
  };

  const useMyLocation = async () => {
    setBusy('loc'); setErr('');
    try { setCoords(await getPosition()); } catch (e) { setErr(e.message); } finally { setBusy(''); }
  };

  const analyze = async (e) => {
    e.preventDefault();
    setBusy('analyze'); setErr('');
    try {
      const { data } = await api.post('/api/emergency/analyze', { message: message.trim(), location: buildLocation(), case_id: null });
      setResult(data);
      setDescription(message.trim());
      const n = data.facts?.people_affected;
      setPeople(Number.isInteger(n) && n >= 0 ? String(n) : '');
      setStage('review');
    } catch (x) { setErr(errMsg(x)); } finally { setBusy(''); }
  };

  const create = async (e) => {
    e.preventDefault();
    setBusy('create'); setErr('');
    try {
      const body = {
        category: result.category ?? null,
        description: description.trim(),
        priority: result.priority,
        people_affected: people === '' ? null : Number(people),
        incident_details: incidentFrom(result.facts, extra),
        location: buildLocation(),
      };
      const { data } = await api.post('/api/emergency/create', body);
      rememberCase(data);
      nav(`/citizen/case/${data.id}`);
    } catch (x) { setErr(errMsg(x)); setBusy(''); }
  };

  if (stage === 'write') {
    return (
      <>
        <PageTitle title="Report an emergency" sub="Tell us what is happening in your own words. We will help organise it." />
        <form onSubmit={analyze} className="panel space-y-4">
          <label className="block text-sm font-bold">What is happening?
            <textarea className="field mt-1 min-h-32" required value={message} onChange={(e) => setMessage(e.target.value)}
              placeholder="Example: My father is not breathing, we are in Gulshan, Karachi" />
          </label>
          <label className="block text-sm font-bold">Address or landmark <span className="font-normal text-navy/60">(optional)</span>
            <input className="field mt-1" value={address} onChange={(e) => setAddress(e.target.value)} />
          </label>
          <div className="flex flex-wrap items-center gap-3">
            <button type="button" className="btn-ghost" onClick={useMyLocation} disabled={busy === 'loc'}>
              {busy === 'loc' ? 'Finding you…' : coords ? 'Location added ✓' : 'Add my current location'}
            </button>
            <span className="text-xs text-navy/60">Your location is saved with the case but is only shared with coordinators if you agree later.</span>
          </div>
          <ErrorBox msg={err} />
          <button className="btn-primary w-full" disabled={busy === 'analyze' || !message.trim()}>
            {busy === 'analyze' ? 'Understanding your message…' : 'Send'}
          </button>
        </form>
      </>
    );
  }

  const facts = Object.entries(result.facts || {}).filter(([, v]) => v !== null && v !== undefined && v !== '');
  return (
    <>
      <PageTitle title="Here is what we understood" sub="Please check it and fix anything that is wrong before creating your case." />
      <div className="space-y-4">
        {result.immediate_action_required && <UrgentBanner />}

        <section className="panel">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-lg font-bold">{result.category ? pretty(result.category) : 'Category not clear yet'}</h2>
            <PriorityBadge value={result.priority} />
          </div>
          {facts.length > 0 && (
            <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
              {facts.map(([k, v]) => <div key={k}><dt className="font-bold">{pretty(k)}</dt><dd>{show(v)}</dd></div>)}
            </dl>
          )}
          {result.risk_indicators?.length > 0 && (
            <p className="mt-3 text-sm"><span className="font-bold">Risks noticed: </span>{result.risk_indicators.map(pretty).join(', ')}</p>
          )}
          {result.missing_information?.length > 0 && (
            <p className="mt-2 text-sm"><span className="font-bold">Still missing: </span>{result.missing_information.map(pretty).join(', ')}</p>
          )}
          <p className="mt-3 text-xs text-navy/60">This is an AI suggestion to help coordinators. A person reviews every case.</p>
        </section>

        <form onSubmit={create} className="panel space-y-4">
          <h2 className="text-lg font-bold">Confirm your case</h2>
          <label className="block text-sm font-bold">Description
            <textarea className="field mt-1 min-h-24" required value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
          <label className="block text-sm font-bold">People affected
            <input className="field mt-1" type="number" min="0" value={people} onChange={(e) => setPeople(e.target.value)} />
          </label>
          <label className="block text-sm font-bold">Anything else coordinators should know? <span className="font-normal text-navy/60">(optional)</span>
            <textarea className="field mt-1" value={extra} onChange={(e) => setExtra(e.target.value)} />
          </label>
          <ErrorBox msg={err} />
          <div className="flex flex-wrap gap-3">
            <button type="button" className="btn-ghost" onClick={() => { setStage('write'); setErr(''); }}>← Edit my message</button>
            <button className="btn-primary" disabled={busy === 'create' || !description.trim()}>{busy === 'create' ? 'Creating…' : 'Create case'}</button>
          </div>
        </form>
      </div>
    </>
  );
}
