import { useEffect, useMemo, useState } from 'react';
import api, { asList, errMsg } from '../../lib/api';
import { Empty, ErrorBox, PageTitle, StatusBadge, SuccessBox } from '../../components/ui';

export default function RoleRequests() {
  const [rows, setRows] = useState(null);
  const [filter, setFilter] = useState('pending'); // 'all' | 'pending' | 'approved' | 'rejected'
  const [err, setErr] = useState('');
  const [ok, setOk] = useState('');
  const [busy, setBusy] = useState('');

  const load = () => {
    setErr('');
    api.get('/api/auth/role-requests')
      .then((r) => setRows(asList(r.data)))
      .catch((e) => setErr(errMsg(e)));
  };

  useEffect(() => { load(); }, []);

  const act = async (id, verb) => {
    setBusy(`${verb}-${id}`);
    setErr('');
    setOk('');
    try {
      const res = await api.post(`/api/auth/role-requests/${id}/${verb}`);
      setOk(res.data?.message || `Role request #${id} ${verb}ed.`);
      await load();
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setBusy('');
    }
  };

  const shown = useMemo(() => {
    const list = rows || [];
    return filter === 'all' ? list : list.filter((r) => r.status === filter);
  }, [rows, filter]);

  return (
    <>
      <PageTitle
        title="Role requests"
        sub="Approve or reject users requesting elevated coordinator or volunteer access."
        right={
          <button type="button" onClick={load} className="btn-ghost">
            ↻ Refresh
          </button>
        }
      />

      <div className="mb-5 flex flex-wrap gap-2 animate-fade-up">
        {['pending', 'approved', 'rejected', 'all'].map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setFilter(tab)}
            className={filter === tab ? 'btn-navy capitalize' : 'btn-ghost capitalize'}
          >
            {tab}
            {rows && (
              <span className="ml-1 rounded-md bg-white/20 px-1.5 py-0.5 text-xs">
                {tab === 'all' ? rows.length : rows.filter((r) => r.status === tab).length}
              </span>
            )}
          </button>
        ))}
      </div>

      <div className="mb-4 space-y-3">
        <ErrorBox msg={err} />
        <SuccessBox msg={ok} />
      </div>

      {!rows && !err && <div className="panel h-32 animate-pulse bg-white/50" />}
      {rows && !shown.length && <Empty>No {filter === 'all' ? '' : filter} role requests.</Empty>}

      <ul className="space-y-3">
        {shown.map((r, idx) => (
          <li
            key={r.id}
            className="panel flex flex-wrap items-center gap-4 animate-fade-up"
            style={{ animationDelay: `${Math.min(idx * 40, 200)}ms` }}
          >
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-bold text-navy">
                  {r.email || r.user_email || r.full_name || `User #${r.user_id}`}
                </p>
                <StatusBadge value={r.status} />
              </div>
              <p className="mt-1 text-sm text-navy/70">
                Requested role: <span className="font-bold capitalize text-navy">{r.requested_role || 'member'}</span>
                {r.created_at && ` · Submitted ${new Date(r.created_at).toLocaleString()}`}
              </p>
            </div>

            {r.status === 'pending' && (
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  className="btn-primary"
                  disabled={busy === `approve-${r.id}` || busy === `reject-${r.id}`}
                  onClick={() => act(r.id, 'approve')}
                >
                  {busy === `approve-${r.id}` ? 'Approving…' : 'Approve'}
                </button>
                <button
                  type="button"
                  className="btn-ghost"
                  disabled={busy === `approve-${r.id}` || busy === `reject-${r.id}`}
                  onClick={() => act(r.id, 'reject')}
                >
                  {busy === `reject-${r.id}` ? 'Rejecting…' : 'Reject'}
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}
