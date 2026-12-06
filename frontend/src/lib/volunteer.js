// API helpers + constants for the Volunteer portal. Matches /api/volunteer/* contracts.
import api from './api';

export const getProfile = () => api.get('/api/volunteer/me').then((r) => r.data);
export const updateProfile = (body) => api.patch('/api/volunteer/me', body).then((r) => r.data);

export const listAssignments = () => api.get('/api/volunteer/assignments').then((r) => r.data);
export const getAssignment = (id) => api.get(`/api/volunteer/assignments/${id}`).then((r) => r.data);

export const acceptAssignment = (id, note) =>
  api.post(`/api/volunteer/assignments/${id}/accept`, { note: note || null }).then((r) => r.data);
export const declineAssignment = (id, note) =>
  api.post(`/api/volunteer/assignments/${id}/decline`, { note: note || null }).then((r) => r.data);
export const reportProgress = (id, stage, note) =>
  api.post(`/api/volunteer/assignments/${id}/progress`, { stage, note: note || null }).then((r) => r.data);
export const completeAssignment = (id, note) =>
  api.post(`/api/volunteer/assignments/${id}/complete`, { note: note || null }).then((r) => r.data);

export const STAGE_LABEL = {
  accepted: 'Accepted',
  declined: 'Declined',
  en_route: 'En route',
  on_scene: 'On scene',
  completed: 'Completed',
};

// Which action buttons make sense given the current stage + assignment status.
export const actionsFor = (assignment) => {
  if (!assignment || assignment.status === 'completed') return [];
  const stage = assignment.current_stage;
  switch (stage) {
    case null:
    case undefined:
      return ['accept', 'decline'];
    case 'declined':
      return ['accept'];
    case 'accepted':
      return ['en_route', 'on_scene', 'complete', 'decline'];
    case 'en_route':
      return ['on_scene', 'complete'];
    case 'on_scene':
      return ['complete'];
    default:
      return ['complete'];
  }
};
