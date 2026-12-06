import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { errMsg } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import BrandLogo from '../../components/BrandLogo';
import { ErrorBox } from '../../components/ui';

export default function VolunteerAuth() {
  const { token, user, login } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState('volunteer@rescueflow.local');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  if (token && user?.role === 'volunteer') return <Navigate to="/volunteer" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErr('');
    try {
      const res = await login(email);
      const role = res?.user?.role;
      if (role === 'volunteer') {
        nav('/volunteer');
      } else {
        setErr(
          `This account is a ${role || 'citizen'}, not a volunteer yet. ` +
            'Ask a coordinator to approve your volunteer access, then log in again.',
        );
        setBusy(false);
      }
    } catch (x) {
      setErr(
        x.response?.status === 404
          ? 'No account found for this email. Please sign up as a volunteer first.'
          : errMsg(x),
      );
      setBusy(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center p-6">
      <div className="w-full max-w-md animate-fade-up">
        <div className="mb-5 flex items-center justify-between">
          <BrandLogo to="/" size="md" subtitle="Volunteer Responder Portal" />
          <Link to="/" className="text-xs font-bold text-navy/70 underline hover:text-navy">
            ← Home
          </Link>
        </div>

        <div className="glass-card">
          <h1 className="text-2xl font-extrabold text-navy">Volunteer log in</h1>
          <p className="mt-1 text-sm text-navy/70">
            Log in to see the tasks a coordinator has approved for you. Demo sign-in: email only, no
            password.
          </p>

          <form onSubmit={submit} className="mt-5 space-y-4">
            <label className="block text-sm font-bold text-navy">
              Email
              <input
                className="field mt-1"
                type="email"
                required
                placeholder="volunteer@rescueflow.local"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="text-navy/60">Quick fill:</span>
              <button
                type="button"
                onClick={() => setEmail('volunteer@rescueflow.local')}
                className="rounded-lg border border-navy/20 bg-sky/50 px-2.5 py-1 font-bold text-navy transition hover:bg-sky"
              >
                volunteer@rescueflow.local
              </button>
            </div>

            <ErrorBox msg={err} />

            <button className="btn-primary w-full py-3" disabled={busy}>
              {busy ? 'Please wait…' : 'Log in →'}
            </button>
          </form>

          <p className="mt-5 border-t border-navy/10 pt-4 text-center text-xs text-navy/65">
            New volunteer?{' '}
            <Link to="/citizen/auth" className="font-bold text-navy underline hover:text-orange">
              Sign up here
            </Link>{' '}
            and pick “Volunteer” — a coordinator approves your access before you get tasks.
          </p>
        </div>
      </div>
    </div>
  );
}
