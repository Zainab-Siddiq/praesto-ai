import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { useAuth } from '../../lib/auth';
import { errMsg } from '../../lib/api';
import BrandLogo from '../../components/BrandLogo';
import { ErrorBox, SuccessBox } from '../../components/ui';

export default function Login() {
  const { token, user, email: currentEmail, login, register } = useAuth();
  const nav = useNavigate();
  const [mode, setMode] = useState('login'); // 'login' | 'request'
  const [name, setName] = useState('');
  const [email, setEmail] = useState('coordinator@rescueflow.local');
  const [phone, setPhone] = useState('');
  const [requestedRole, setRequestedRole] = useState('coordinator');
  const [err, setErr] = useState('');
  const [ok, setOk] = useState('');
  const [busy, setBusy] = useState(false);

  if (token && user?.role === 'coordinator') return <Navigate to="/coordinator" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErr('');
    setOk('');
    try {
      if (mode === 'login') {
        await login(email);
        nav('/coordinator');
      } else {
        const payload = {
          name: name.trim(),
          email: email.trim(),
          requested_role: requestedRole,
        };
        if (phone.trim()) payload.phone = phone.trim();
        const res = await register(payload);
        setOk(res?.message || 'Role request submitted for coordinator approval.');
      }
    } catch (x) {
      setErr(errMsg(x));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <section className="relative flex flex-col justify-between overflow-hidden bg-navy p-8 text-cream sm:p-12">
        <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-orange/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-sky/15 blur-3xl" />

        <div className="relative z-10 flex items-center justify-between">
          <BrandLogo to="/" size="lg" dark subtitle="Relief Operations" />
          <Link to="/" className="rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-bold text-cream transition hover:bg-white/20">
            ← Home
          </Link>
        </div>

        <div className="relative z-10 my-12 animate-fade-up">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-bold uppercase tracking-wider text-orange-soft">
            <span className="h-2 w-2 rounded-full bg-orange" />
            Human-in-the-loop Dispatch
          </span>
          <h1 className="mt-5 font-display text-4xl font-extrabold leading-tight sm:text-5xl">
            Every case,<br />one calm desk.
          </h1>
          <p className="mt-4 max-w-md text-base text-cream/80">
            Review citizen-shared emergencies, inspect AI-extracted facts and priority recommendations, and approve resource &amp; volunteer assignments deterministically.
          </p>
        </div>

        <div className="relative z-10 flex flex-wrap items-center gap-4 text-xs text-cream/70">
          <span>Demo auth: email only (no password required)</span>
          <span>•</span>
          <Link to="/citizen/auth" className="font-bold text-orange-soft underline hover:text-white">
            Need help? Citizen Portal →
          </Link>
        </div>
      </section>

      <section className="flex items-center justify-center p-6 sm:p-12">
        <div className="glass-card w-full max-w-md animate-fade-up">
          <div className="mb-6 flex rounded-xl bg-navy/5 p-1">
            <button
              type="button"
              onClick={() => { setMode('login'); setErr(''); setOk(''); }}
              className={`flex-1 rounded-lg py-2 text-sm font-bold transition-all ${
                mode === 'login' ? 'bg-white text-navy shadow-sm' : 'text-navy/60 hover:text-navy'
              }`}
            >
              Coordinator Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode('request'); setEmail(''); setErr(''); setOk(''); }}
              className={`flex-1 rounded-lg py-2 text-sm font-bold transition-all ${
                mode === 'request' ? 'bg-white text-navy shadow-sm' : 'text-navy/60 hover:text-navy'
              }`}
            >
              Request Access
            </button>
          </div>

          <h2 className="text-2xl font-extrabold text-navy">
            {mode === 'login' ? 'Coordinator log in' : 'Request elevated role'}
          </h2>
          <p className="mt-1 text-sm text-navy/70">
            {mode === 'login'
              ? 'Sign in with your coordinator email. No password is required by the API.'
              : 'Self-registration creates a citizen account and opens a pending request for coordinator approval.'}
          </p>

          {token && user?.role && user.role !== 'coordinator' && (
            <div className="mt-4 rounded-xl border border-navy/15 bg-sky/50 px-3.5 py-2.5 text-xs text-navy">
              Currently signed in as <strong>{currentEmail}</strong> ({user.role}). Sign in with a coordinator email below to switch accounts.
            </div>
          )}

          <form onSubmit={submit} className="mt-5 space-y-4">
            {mode === 'request' && (
              <label className="block text-sm font-bold text-navy">
                Full name
                <input
                  className="field mt-1"
                  required
                  placeholder="Ayesha Khan"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </label>
            )}

            <label className="block text-sm font-bold text-navy">
              Email
              <input
                className="field mt-1"
                type="email"
                required
                placeholder="coordinator@rescueflow.local"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>

            {mode === 'login' && (
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="text-navy/60">Quick fill:</span>
                <button
                  type="button"
                  onClick={() => setEmail('coordinator@rescueflow.local')}
                  className="rounded-lg border border-navy/20 bg-sky/50 px-2.5 py-1 font-bold text-navy transition hover:bg-sky"
                >
                  coordinator@rescueflow.local
                </button>
              </div>
            )}

            {mode === 'request' && (
              <>
                <label className="block text-sm font-bold text-navy">
                  Phone <span className="font-normal text-navy/50">(optional)</span>
                  <input
                    className="field mt-1"
                    type="tel"
                    placeholder="+92 300 0000000"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                  />
                </label>

                <label className="block text-sm font-bold text-navy">
                  Requested role
                  <select
                    className="field mt-1"
                    value={requestedRole}
                    onChange={(e) => setRequestedRole(e.target.value)}
                  >
                    <option value="coordinator">Coordinator</option>
                    <option value="volunteer">Volunteer</option>
                  </select>
                </label>
              </>
            )}

            <ErrorBox msg={err} />
            <SuccessBox msg={ok} />

            <button className="btn-primary w-full py-3" disabled={busy}>
              {busy
                ? 'Please wait…'
                : mode === 'login'
                  ? 'Enter Coordinator Desk →'
                  : 'Submit Role Request'}
            </button>
          </form>
        </div>
      </section>
    </div>
  );
}
