import { URGENT_STEPS } from '../../lib/citizen';

export default function UrgentBanner() {
  return (
    <div role="alert" className="rounded-xl bg-orange-deep p-5 text-white">
      <p className="font-display text-xl font-extrabold">This looks urgent. Get help now.</p>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
        {URGENT_STEPS.map((s) => <li key={s}>{s}</li>)}
      </ul>
    </div>
  );
}
