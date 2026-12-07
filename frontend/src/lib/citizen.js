// Small helpers used only by the citizen (M3) screens.

const KEY = 'praesto_my_cases';

export const getMyCases = () => {
  try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; }
};

export const rememberCase = (c) => {
  const list = getMyCases().filter((x) => x.id !== c.id);
  list.unshift({ id: c.id, case_code: c.case_code, category: c.category, priority: c.priority, created_at: c.created_at });
  try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, 30))); } catch { /* storage full or blocked */ }
};

export const pretty = (s) => {
  const t = String(s ?? '').replace(/_/g, ' ').trim();
  return t ? t.charAt(0).toUpperCase() + t.slice(1) : '';
};

// The backend does not send guidance text, so these are the generic safety steps shown
// whenever immediate_action_required is true (or a case is P1). Review before real use.
export const URGENT_STEPS = [
  'Call your local emergency number now (in Pakistan: Rescue 1122).',
  'If it is safe to do so, move yourself and others away from the danger.',
  'Stay on the line and follow what the emergency operator tells you.',
  'Do not wait for this app. It cannot dispatch help by itself.',
];

export const getPosition = () =>
  new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject(new Error('Location is not supported on this device.'));
    navigator.geolocation.getCurrentPosition(
      (p) => resolve({ latitude: p.coords.latitude, longitude: p.coords.longitude }),
      () => reject(new Error('Could not get your location. You can still type an address.')),
      { timeout: 10000 },
    );
  });

export const fmtDate = (v) => {
  if (!v) return '';
  const d = new Date(v);
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleString();
};
