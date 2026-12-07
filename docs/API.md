# RescueFlow AI — API Contracts (Frozen v1)

> **Status:** Frozen for M1, M2, M3, and M4 integration.  
> **Rule:** Do not rename or remove shared fields without coordinating a versioned update with M1.

---

## 1. Frozen Priority Enum (Shared Across M1, M2, M4)

All layers MUST use these exact stored string values:

| Stored Value | Meaning | UI Label (M4) |
|---|---|---|
| `P1` | Reported immediate threat to life | Critical |
| `P2` | Serious, needs urgent review | High |
| `P3` | Assistance needed, no immediate threat | Moderate |
| `P4` | Non-urgent request | Low |
| `Unknown` | Insufficient information to recommend a level | Needs review |

---

## 2. Case & Assignment Status Enums

- **Case `status`**: `"new"`, `"in_review"`, `"assigned"`, `"in_progress"`, `"resolved"`, `"closed"`
- **Assignment `status`**: `"pending"`, `"approved"`, `"rejected"`, `"completed"`
- **User `role`**: `"citizen"`, `"coordinator"`, `"volunteer"`

---

## 3. Authentication & Roles (MVP)

> **Security Note:** This is a minimal MVP authentication mechanism for hackathon/demo coordination (HMAC-SHA256 signed bearer tokens, no plain-text passwords). It is **not** production-grade IAM/OAuth.

- Coordinator-only endpoints enforce role checks **server-side** via `Authorization: Bearer <token>`.
- Obtain a token for a seeded demo user via `POST /api/auth/token`.
- Missing/invalid token returns `401 Unauthorized`.
- Valid token with insufficient role (e.g., `citizen` calling a `coordinator` endpoint) returns `403 Forbidden`.

---

## 4. Standard Error Format

All error responses return JSON with a `detail` field:

```json
{
  "detail": "Human-readable explanation of the error"
}
```

- `400 Bad Request`: Business rule violation (e.g., over-allocating stock, missing consent, already approved).
- `401 Unauthorized`: Missing or invalid bearer token.
- `403 Forbidden`: Authenticated user lacks the required role (e.g., non-coordinator).
- `404 Not Found`: Case, assignment, resource, or user not found.
- `422 Unprocessable Entity`: Request validation failure (Pydantic).

---

## 5. Endpoints

### Health Check

#### `GET /health`
- **Auth:** None
- **Response (`200 OK`):**
```json
{
  "status": "ok"
}
```

---

### Authentication (MVP)

#### `POST /api/auth/token`
Issue an MVP signed bearer token for an existing user (e.g., seeded coordinator or citizen).
- **Auth:** None
- **Request:**
```json
{
  "email": "coordinator@rescueflow.local"
}
```
- **Response (`200 OK`):**
```json
{
  "access_token": "<signed-token>",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "name": "Maya Coordinator",
    "email": "coordinator@rescueflow.local",
    "phone": "+1-555-0101",
    "role": "coordinator",
    "created_at": "2026-12-04T15:00:00Z"
  }
}
```
- **Errors:** `404` if email is not found.

---

### Citizen Emergency Endpoints (M3 + M2)

#### `POST /api/emergency/analyze`
Analyze a raw emergency report using the AI workflow integration seam (unknown fields remain `null` / listed in `missing_information`).
- **Auth:** None
- **Request:**
```json
{
  "message": "There is a fire and two people are trapped",
  "location": null,
  "case_id": null
}
```
- **Response (`200 OK`):**
```json
{
  "category": "fire",
  "priority": "P1",
  "facts": {
    "people_affected": 2,
    "people_trapped": true
  },
  "risk_indicators": ["active_fire", "people_trapped"],
  "missing_information": ["location"],
  "immediate_action_required": true
}
```
- **Errors:** `422` invalid input; `502` if AI workflow fails (never fabricates data).

#### `POST /api/emergency/create`
Create and persist a new emergency case, optional incident details, optional location, and an initial `case_created` timeline event. New cases start with `is_shared: false` until the citizen explicitly consents via `/share`.
- **Auth:** None
- **Request:**
```json
{
  "category": "fire",
  "description": "There is a fire and two people are trapped",
  "priority": "P1",
  "people_affected": 2,
  "incident_details": {
    "age": null,
    "relationship": "neighbor",
    "conscious": true,
    "breathing": null,
    "bleeding": null,
    "injury": null,
    "additional_information": "Smoke visible from second floor"
  },
  "location": {
    "latitude": 24.8607,
    "longitude": 67.0011,
    "address": "Sector 4, Demo Street",
    "shared_by_user": false
  }
}
```
- **Response (`201 Created`):**
```json
{
  "id": 1,
  "case_code": "RF-2026-0001",
  "category": "fire",
  "description": "There is a fire and two people are trapped",
  "priority": "P1",
  "status": "new",
  "people_affected": 2,
  "is_shared": false,
  "created_at": "2026-12-04T15:00:00Z",
  "updated_at": "2026-12-04T15:00:00Z",
  "incident_details": {
    "id": 1,
    "case_id": 1,
    "age": null,
    "relationship": "neighbor",
    "conscious": true,
    "breathing": null,
    "bleeding": null,
    "injury": null,
    "additional_information": "Smoke visible from second floor"
  },
  "locations": [
    {
      "id": 1,
      "case_id": 1,
      "latitude": 24.8607,
      "longitude": 67.0011,
      "address": "Sector 4, Demo Street",
      "shared_by_user": false
    }
  ],
  "assignments": [],
  "timeline_events": [
    {
      "id": 1,
      "case_id": 1,
      "event_type": "case_created",
      "description": "Emergency case RF-2026-0001 created",
      "created_at": "2026-12-04T15:00:00Z",
      "created_by": "citizen"
    }
  ]
}
```

#### `GET /api/emergency/{id}`
Retrieve a full emergency case by numeric `id`.
- **Auth:** None
- **Response (`200 OK`):** Same structure as `POST /api/emergency/create`.
- **Errors:** `404` if case does not exist.

#### `POST /api/emergency/{id}/share`
Record explicit citizen consent to share the case with relief coordinators (`is_shared = true`) and optionally share location (`shared_by_user = true`). Writes a `case_shared` timeline event.
- **Auth:** None
- **Request:**
```json
{
  "consent_given": true,
  "share_location": true
}
```
- **Response (`200 OK`):**
```json
{
  "id": 1,
  "case_code": "RF-2026-0001",
  "is_shared": true,
  "location_shared": true,
  "message": "Case shared with relief coordinators."
}
```
- **Errors:** `400` if `consent_given` is `false`; `404` if case not found.

#### `GET /api/emergency/{id}/timeline`
Return all timeline/audit events for a case in chronological order (oldest to newest).
- **Auth:** None
- **Response (`200 OK`):**
```json
[
  {
    "id": 1,
    "case_id": 1,
    "event_type": "case_created",
    "description": "Emergency case RF-2026-0001 created",
    "created_at": "2026-12-04T15:00:00Z",
    "created_by": "citizen"
  }
]
```
- **Errors:** `404` if case not found.

---

### Facilities Endpoint (M3)

#### `GET /api/facilities/nearby`
Return static verified reference facilities from seed data, optionally sorted by distance (`km`) when `lat` and `lng` query parameters are provided. Never claims live bed/ambulance availability.
- **Auth:** None
- **Query Params (optional):** `lat` (float), `lng` (float), `limit` (int, default `10`)
- **Response (`200 OK`):**
```json
[
  {
    "id": "fac-001",
    "name": "Central Relief Medical Center (Demo)",
    "type": "hospital",
    "address": "100 Civic Center Blvd, Demo City",
    "latitude": 24.8615,
    "longitude": 67.0099,
    "phone": "+1-555-0200",
    "verified": true,
    "distance_km": 0.89,
    "disclaimer": "Reference directory entry only; does not indicate live bed, staff, or ambulance availability."
  }
]
```

---

### Coordinator & Relief Endpoints (M4)

#### `GET /api/requests`
List citizen cases that have been explicitly shared (`is_shared = true`). Supports optional filtering by `status` and `priority`.
- **Auth:** `coordinator` role required (`401`/`403` otherwise)
- **Query Params (optional):** `status`, `priority`
- **Response (`200 OK`):** Array of `RequestListItemOut`.

#### `PATCH /api/requests/{id}/status`
Update the lifecycle status of a shared emergency case and write a `status_changed` timeline event.
- **Auth:** `coordinator` role required (`401`/`403` otherwise)
- **Request:**
```json
{
  "status": "in_review"
}
```
- **Response (`200 OK`):** Full `CaseOut`.
- **Errors:** `400` if case is not shared yet; `401`/`403` auth errors; `404` if case not found.

#### `GET /api/resources`
Return current relief inventory from the `resources` table.
- **Auth:** None (read-only inventory counts)
- **Response (`200 OK`):**
```json
[
  {
    "id": 1,
    "name": "Drinking Water",
    "category": "water",
    "quantity": 100,
    "available_quantity": 100,
    "location": "Central Depot (Demo)",
    "updated_at": "2026-12-04T15:00:00Z"
  }
]
```

#### `POST /api/assignments/suggest`
Generate resource/volunteer assignment suggestions for a shared case and persist them as `pending` assignments (never modifying inventory or auto-approving). Writes an `assignment_suggested` timeline event.
- **Auth:** `coordinator` role required (`401`/`403` otherwise)
- **Request:**
```json
{
  "case_id": 1
}
```
- **Response (`200 OK`):**
```json
{
  "case_id": 1,
  "suggestions": [
    {
      "id": 1,
      "case_id": 1,
      "volunteer_id": 1,
      "resource_id": 1,
      "quantity": 5,
      "status": "pending",
      "approved_by": null,
      "created_at": "2026-12-04T15:05:00Z",
      "resource": { "...": "..." },
      "volunteer": { "...": "..." }
    }
  ],
  "note": "Suggestions are created in 'pending' status. A human coordinator must approve before stock or volunteer availability changes."
}
```
- **Errors:** `400` if case is not shared; `401`/`403` auth errors; `404` if case not found.

#### `POST /api/assignments/{id}/approve`
Coordinator-only deterministic approval. Atomically verifies `quantity <= available_quantity`, decrements `resources.available_quantity`, updates volunteer status if assigned, sets `status = "approved"` and `approved_by = current_user.id`, and writes an `assignment_approved` timeline event.
- **Auth:** `coordinator` role required (`401`/`403` otherwise)
- **Response (`200 OK`):**
```json
{
  "assignment": {
    "id": 1,
    "case_id": 1,
    "volunteer_id": 1,
    "resource_id": 1,
    "quantity": 5,
    "status": "approved",
    "approved_by": 1,
    "created_at": "2026-12-04T15:05:00Z",
    "resource": { "...": "..." },
    "volunteer": { "...": "..." }
  },
  "remaining_available_quantity": 95,
  "message": "Assignment approved and inventory updated deterministically."
}
```
- **Errors:**
  - `400` if assignment is already approved/rejected or `quantity > available_quantity` (`"Not enough stock"`).
  - `401` / `403` if caller is missing token or not a coordinator.
  - `404` if assignment not found.
