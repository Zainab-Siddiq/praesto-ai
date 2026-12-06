import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../../lib/auth';
import BrandLogo from '../BrandLogo';

const links = [
  ['/coordinator', 'Requests'],
  ['/coordinator/inventory', 'Inventory'],
  ['/coordinator/role-requests', 'Role requests'],
];

export default function CoordinatorLayout() {
  const { email, logout } = useAuth();
  const nav = useNavigate();

  return (
    <div className="min-h-screen md:flex">
      <aside className="glass-dark m-0 rounded-none border-x-0 border-t-0 md:sticky md:top-0 md:m-4 md:flex md:h-[calc(100vh-2rem)] md:w-64 md:shrink-0 md:flex-col md:rounded-3xl md:border">
        <div className="flex items-center justify-between p-5 md:block">
          <BrandLogo to="/" size="md" dark subtitle="Coordinator desk" />
          <button
            className="text-xs font-bold text-cream/80 underline md:hidden"
            onClick={() => { logout(); nav('/login'); }}
          >
            Log out
          </button>
        </div>

        <nav className="flex gap-1.5 overflow-x-auto px-3 pb-3 md:flex-1 md:flex-col md:px-4 md:pb-0">
          {links.map(([to, label]) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/coordinator'}
              className={({ isActive }) =>
                `whitespace-nowrap rounded-xl px-3.5 py-2.5 text-sm font-bold transition-all duration-200 ${
                  isActive
                    ? 'bg-orange text-white shadow-md shadow-orange/30'
                    : 'text-cream/80 hover:bg-white/10 hover:text-white'
                }`
              }
            >
              {label}
            </NavLink>
          ))}
          <NavLink
            to="/"
            className="whitespace-nowrap rounded-xl px-3.5 py-2.5 text-sm font-medium text-cream/60 transition-colors hover:bg-white/10 hover:text-white md:mt-auto"
          >
            ← Project Home
          </NavLink>
        </nav>

        <div className="hidden border-t border-white/10 p-5 text-xs md:block">
          <p className="text-[11px] uppercase tracking-wider text-cream/50">Signed in as</p>
          <p className="mt-1 mb-3 break-all font-medium text-cream/90">{email || 'Coordinator'}</p>
          <button
            className="w-full rounded-xl border border-white/20 bg-white/10 px-3 py-2 text-xs font-bold text-white transition-all hover:bg-white/20"
            onClick={() => { logout(); nav('/login'); }}
          >
            Log out
          </button>
        </div>
      </aside>

      <main className="mx-auto w-full max-w-5xl flex-1 p-5 md:p-10">
        <Outlet />
      </main>
    </div>
  );
}
