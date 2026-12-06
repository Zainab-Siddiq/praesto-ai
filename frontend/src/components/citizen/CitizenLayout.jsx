import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../../lib/auth';
import BrandLogo from '../BrandLogo';

const links = [
  ['/citizen', 'Report'],
  ['/citizen/cases', 'My cases'],
  ['/citizen/facilities', 'Nearby help'],
];

export default function CitizenLayout() {
  const { logout } = useAuth();
  const nav = useNavigate();
  return (
    <div className="min-h-screen">
      <header className="glass-dark sticky top-0 z-30 rounded-none border-x-0 border-t-0">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center gap-3 px-5 py-3.5">
          <BrandLogo to="/" size="sm" dark className="mr-auto" />
          <nav className="flex flex-wrap gap-1.5">
            {links.map(([to, label]) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/citizen'}
                className={({ isActive }) =>
                  `rounded-xl px-3.5 py-2 text-sm font-bold transition-all duration-200 ${
                    isActive
                      ? 'bg-orange text-white shadow-md shadow-orange/25'
                      : 'text-cream/80 hover:bg-white/10 hover:text-white'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>
          <button
            className="rounded-xl border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-bold text-cream transition hover:bg-white/20"
            onClick={() => { logout(); nav('/citizen/auth'); }}
          >
            Log out
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-4xl p-5 sm:p-8"><Outlet /></main>
      <footer className="mx-auto max-w-4xl p-5 text-xs text-navy/70">
        Praesto AI is decision-support software. It is not a replacement for emergency services and does not dispatch help
        or diagnose anyone. In a real emergency, contact your local emergency services immediately.
      </footer>
    </div>
  );
}
