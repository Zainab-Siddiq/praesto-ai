import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { errMsg } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import BrandLogo from '../../components/BrandLogo';
import { ErrorBox, SuccessBox } from '../../components/ui';

export default function CitizenAuth() {
  const { token, login, register } = useAuth();
  const nav = useNavigate();
  const [mode, setMode] = useState('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('citizen@rescueflow.local');
  const [phone, setPhone] = useState('');
  const [requestedRole, setRequestedRole] = useState('citizen');
  const [err, setErr] = useState('');
  const [ok, setOk] = useState('');
  const [busy, setBusy] = useState(false);

  if (token) return <Navigate to="/citizen" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErr('');
    setOk('');
    try {
      if (mode === 'register') {
        const body = {
          name: name.trim(),
          email: email.trim(),
          requested_role: requestedRole,
        };
        if (phone.trim()) body.phone = phone.trim();
        const res = await register(body);
        if (res?.role_request) {
          setOk(res.message || 'Account created with a pending role request.');
          setTimeout(() => nav('/citizen'), 900);
        } else {
          nav('/citizen');
        }
      } else {
        await login(email);
        nav('/citizen');
      }
    } catch (x) {
      setErr(x.response?.status === 404 ? 'No account found for this email. Please sign up first.' : errMsg(x));
      setBusy(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center p-6">
      <div className="w-full max-w-md animate-fade-up">
        <div className="mb-5 flex items-center justify-between">
          <BrandLogo to="/" size="md" subtitle="Citizen Emergency Portal" />
          <Link to="/" className="text-xs font-bold text-navy/70 underline hover:text-navy">
            ← Home
          </Link>
        </div>

        <div className="glass-card">
          <div className="mb-6 flex rounded-xl bg-navy/5 p-1">
            <button
              type="button"
              onClick={() => { setMode('login'); setErr(''); setOk(''); }}
              className={`flex-1 rounded-lg py-2 text-sm font-bold transition-all ${
                mode === 'login' ? 'bg-white text-navy shadow-sm' : 'text-navy/60 hover:text-navy'
              }`}
            >
              Log in
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setEmail(''); setErr(''); setOk(''); }}
              className={`flex-1 rounded-lg py-2 text-sm font-bold transition-all ${
                mode === 'register' ? 'bg-white text-navy shadow-sm' : 'text-navy/60 hover:text-navy'
              }`}
            >
              Sign up
            </button>
          </div>

          <h1 className="text-2xl font-extrabold text-navy">
            {mode === 'login' ? 'Log in to get help' : 'Create your account'}
          </h1>
          <p className="mt-1 text-sm text-navy/70">
            {mode === 'login'
              ? 'Demo sign-in: no password needed, just your email.'
              : 'Register as a citizen to report emergencies and track your cases.'}
          </p>

          <form onSubmit={submit} className="mt-5 space-y-4">
            {mode === 'register' && (
              <label className="block text-sm font-bold text-navy">
                Full name
                <input
                  className="field mt-1"
                  required
                  placeholder="Ali Raza"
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
                placeholder="citizen@rescueflow.local"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>

            {mode === 'login' && (
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="text-navy/60">Quick fill:</span>
                <button
                  type="button"
                  onClick={() => setEmail('citizen@rescueflow.local')}
                  className="rounded-lg border border-navy/20 bg-sky/50 px-2.5 py-1 font-bold text-navy transition hover:bg-sky"
                >
                  citizen@rescueflow.local
                </button>
              </div>
            )}

            {mode === 'register' && (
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
                  Account type
                  <select
                    className="field mt-1"
                    value={requestedRole}
                    onChange={(e) => setRequestedRole(e.target.value)}
                  >
                    <option value="citizen">Citizen (instant access)</option>
                    <option value="volunteer">Volunteer (requires coordinator approval)</option>
                    <option value="coordinator">Coordinator (requires coordinator approval)</option>
                  </select>
                </label>
              </>
            )}

            <ErrorBox msg={err} />
            <SuccessBox msg={ok} />

            <button className="btn-primary w-full py-3" disabled={busy}>
              {busy ? 'Please wait…' : mode === 'login' ? 'Log in →' : 'Create account →'}
            </button>
          </form>

          <p className="mt-5 border-t border-navy/10 pt-4 text-center text-xs text-navy/65">
            Are you a relief coordinator?{' '}
            <Link to="/login" className="font-bold text-navy underline hover:text-orange">
              Coordinator Desk Login
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
