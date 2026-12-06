import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../../lib/auth';
import BrandLogo from '../BrandLogo';

const links = [
  ['/volunteer', 'My assignments'],
  ['/volunteer/profile', 'My profile'],
];

export default function VolunteerLayout() {
  const { logout } = useAuth();
  const nav = useNavigate();
  return (
    <div className="min-h-screen">
      <header className="glass-dark sticky top-0 z-30 rounded-none border-x-0 border-t-0">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center gap-3 px-5 py-3.5">
          <BrandLogo to="/" size="sm" dark className="mr-auto" subtitle="Volunteer responder" />
          <nav className="flex flex-wrap gap-1.5">
            {links.map(([to, label]) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/volunteer'}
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
            onClick={() => {
              logout();
              nav('/volunteer/auth');
            }}
          >
            Log out
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-4xl p-5 sm:p-8">
        <Outlet />
      </main>
      <footer className="mx-auto max-w-4xl p-5 text-xs text-navy/70">
        Praesto AI is decision-support software and does not dispatch emergency services. Follow your
        coordinator's instructions and your own safety training. In a life-threatening situation, contact
        your local emergency number immediately.
      </footer>
    </div>
  );
}
