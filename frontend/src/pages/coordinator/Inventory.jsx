import { useEffect, useMemo, useState } from 'react';
import api, { asList, errMsg } from '../../lib/api';
import { Empty, ErrorBox, PageTitle } from '../../components/ui';

export default function Inventory() {
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState('');
  const [category, setCategory] = useState('');

  const load = () => {
    setErr('');
    api.get('/api/resources')
      .then((r) => setRows(asList(r.data)))
      .catch((e) => setErr(errMsg(e)));
  };

  useEffect(() => { load(); }, []);

  const categories = useMemo(() => {
    const set = new Set((rows || []).map((r) => r.category).filter(Boolean));
    return Array.from(set);
  }, [rows]);

  const shown = useMemo(
    () => (rows || []).filter((r) => !category || r.category === category),
    [rows, category],
  );

  return (
    <>
      <PageTitle
        title="Relief Inventory"
        sub="Live available vs. total stock across relief depots. Decrements deterministically on assignment approval."
        right={
          <button type="button" onClick={load} className="btn-ghost">
            ↻ Refresh
          </button>
        }
      />

      {categories.length > 0 && (
        <div className="mb-5 flex flex-wrap gap-2 animate-fade-up">
          <button
            type="button"
            onClick={() => setCategory('')}
            className={!category ? 'btn-navy' : 'btn-ghost'}
          >
            All ({rows?.length || 0})
          </button>
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={category === cat ? 'btn-navy capitalize' : 'btn-ghost capitalize'}
            >
              {cat}
            </button>
          ))}
        </div>
      )}

      <ErrorBox msg={err} />
      {!rows && !err && <div className="panel h-48 animate-pulse bg-white/50" />}
      {rows && !shown.length && <Empty>No resources match this filter.</Empty>}

      {!!shown.length && (
        <div className="panel overflow-x-auto !p-0 animate-fade-up">
          <table className="w-full text-left text-sm">
            <thead className="bg-navy text-cream">
              <tr>
                <th className="p-4">Resource</th>
                <th className="p-4">Category</th>
                <th className="p-4">Location</th>
                <th className="p-4">Available / Total</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((r, i) => {
                const avail = Number(r.available_quantity ?? r.quantity ?? 0);
                const total = Number(r.quantity ?? avail);
                const pct = total > 0 ? Math.min(100, Math.round((avail / total) * 100)) : 0;
                return (
                  <tr key={r.id ?? i} className="border-t border-navy/10 transition hover:bg-white/60">
                    <td className="p-4 font-bold text-navy">{r.name || r.resource_name}</td>
                    <td className="p-4">
                      <span className="rounded-lg bg-sky/70 px-2.5 py-1 text-xs font-bold capitalize text-navy">
                        {r.category || '—'}
                      </span>
                    </td>
                    <td className="p-4 text-navy/75">{r.location || 'Central Depot'}</td>
                    <td className="p-4">
                      <div className="flex items-center gap-3">
                        <span className={`font-bold tabular-nums ${avail === 0 ? 'text-orange-deep' : 'text-navy'}`}>
                          {avail} / {total}
                        </span>
                        <div className="h-2 w-24 overflow-hidden rounded-full bg-navy/10">
                          <div
                            className={`h-full rounded-full transition-all duration-500 ${
                              avail === 0 ? 'bg-orange-deep' : pct < 30 ? 'bg-orange' : 'bg-emerald-600'
                            }`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
