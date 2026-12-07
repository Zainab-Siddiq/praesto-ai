import { Link } from 'react-router-dom';
import { Empty, PageTitle, PriorityBadge } from '../../components/ui';
import { fmtDate, getMyCases, pretty } from '../../lib/citizen';

export default function MyCases() {
  const cases = getMyCases();
  return (
    <>
      <PageTitle title="My cases" sub="Cases you created on this device." />
      {!cases.length && <Empty>No cases yet. <Link to="/citizen" className="font-bold underline">Report an emergency</Link></Empty>}
      <ul className="space-y-3">
        {cases.map((c) => (
          <li key={c.id}>
            <Link to={`/citizen/case/${c.id}`} className="panel block hover:border-orange">
              <div className="flex flex-wrap items-center gap-2">
                <PriorityBadge value={c.priority} />
                <span className="text-sm font-bold">{c.category ? pretty(c.category) : 'Uncategorised'}</span>
                <span className="ml-auto text-xs text-navy/60">{c.case_code} · {fmtDate(c.created_at)}</span>
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
