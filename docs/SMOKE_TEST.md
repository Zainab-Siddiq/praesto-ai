# RescueFlow AI — Backend Smoke Test Record (Step 14)

- **Executed at (UTC):** 2026-12-04T16:13:26.145876+00:00
- **Flow verified:** `create -> share -> /requests -> suggest -> approve -> timeline`
- **Verification rule:** HTTP responses AND live PostgreSQL rows verified after every step.

## Step 1: Create Emergency Case
- **Request:** `POST /api/emergency/create`
```json
{
  "category": "fire",
  "description": "[SMOKE TEST] Electrical fire in storage room; two people trapped.",
  "priority": "P1",
  "people_affected": 2,
  "incident_details": {
    "age": null,
    "relationship": "witness",
    "conscious": true,
    "breathing": null,
    "bleeding": false,
    "injury": null,
    "additional_information": "Smoke test verification case"
  },
  "location": {
    "latitude": 24.8612,
    "longitude": 67.0055,
    "address": "Smoke Test Ave, Sector 1",
    "shared_by_user": false
  }
}
```
- **Response Status:** `201`
```json
{
  "id": 5,
  "case_code": "RF-2026-5B8E4A",
  "category": "fire",
  "description": "[SMOKE TEST] Electrical fire in storage room; two people trapped.",
  "priority": "P1",
  "status": "new",
  "people_affected": 2,
  "is_shared": false,
  "created_at": "2026-12-04T16:13:26.862303Z",
  "updated_at": "2026-12-04T16:13:26.862303Z",
  "incident_details": {
    "id": 5,
    "case_id": 5,
    "age": null,
    "relationship": "witness",
    "conscious": true,
    "breathing": null,
    "bleeding": false,
    "injury": null,
    "additional_information": "Smoke test verification case"
  },
  "locations": [
    {
      "id": 5,
      "case_id": 5,
      "latitude": 24.8612,
      "longitude": 67.0055,
      "address": "Smoke Test Ave, Sector 1",
      "shared_by_user": false
    }
  ],
  "assignments": [],
  "timeline_events": [
    {
      "id": 12,
      "case_id": 5,
      "event_type": "case_created",
      "description": "Emergency case RF-2026-5B8E4A created",
      "created_at": "2026-12-04T16:13:27.173173Z",
      "created_by": "citizen"
    }
  ]
}
```
- **Verified Database Row State:**
```json
{
  "emergency_cases": {
    "id": 5,
    "case_code": "RF-2026-5B8E4A",
    "priority": "P1",
    "status": "new",
    "is_shared": false
  },
  "locations": {
    "id": 5,
    "shared_by_user": false
  }
}
```

## Step 2: Share Case with Explicit Consent
- **Request:** `POST /api/emergency/5/share`
```json
{
  "consent_given": true,
  "share_location": true
}
```
- **Response Status:** `200`
```json
{
  "id": 5,
  "case_code": "RF-2026-5B8E4A",
  "is_shared": true,
  "location_shared": true,
  "message": "Case shared with relief coordinators."
}
```
- **Verified Database Row State:**
```json
{
  "emergency_cases.is_shared": true,
  "locations.shared_by_user": true
}
```

## Step 3: Verify Shared Case Appears in Coordinator Requests
- **Request:** `GET /api/requests`
```json
null
```
- **Response Status:** `200`
```json
[
  {
    "id": 5,
    "case_code": "RF-2026-5B8E4A",
    "category": "fire",
    "description": "[SMOKE TEST] Electrical fire in storage room; two people trapped.",
    "priority": "P1",
    "status": "new",
    "people_affected": 2,
    "is_shared": true,
    "created_at": "2026-12-04T16:13:26.862303Z",
    "updated_at": "2026-12-04T16:13:28.247430Z",
    "locations": [
      {
        "id": 5,
        "case_id": 5,
        "latitude": 24.8612,
        "longitude": 67.0055,
        "address": "Smoke Test Ave, Sector 1",
        "shared_by_user": true
      }
    ]
  },
  {
    "id": 4,
    "case_code": "RF-2026-F737CC",
    "category": "fire",
    "description": "[SMOKE TEST] Electrical fire in storage room; two people trapped.",
    "priority": "P1",
    "status": "new",
    "people_affected": 2,
    "is_shared": true,
    "created_at": "2026-12-04T16:11:58.506942Z",
    "updated_at": "2026-12-04T16:12:00.722558Z",
    "locations": [
      {
        "id": 4,
        "case_id": 4,
        "latitude": 24.8612,
        "longitude": 67.0055,
        "address": "Smoke Test Ave, Sector 1",
        "shared_by_user": true
      }
    ]
  },
  {
    "id": 1,
    "case_code": "RF-DEMO-0001",
    "category": "fire",
    "description": "[DEMO] Kitchen fire reported in apartment block; two occupants need evacuation.",
    "priority": "P1",
    "status": "in_review",
    "people_affected": 2,
    "is_shared": true,
    "created_at": "2026-12-04T15:48:31.967066Z",
    "updated_at": "2026-12-04T15:48:31.967066Z",
    "locations": [
      {
        "id": 1,
        "case_id": 1,
        "latitude": 24.8607,
        "longitude": 67.0011,
        "address": "12 Demo Oak Street, Sector 4",
        "shared_by_user": true
      }
    ]
  },
  {
    "id": 2,
    "case_code": "RF-DEMO-0002",
    "category": "flood",
    "description": "[DEMO] Street flooding blocking access; family requesting drinking water.",
    "priority": "P2",
    "status": "new",
    "people_affected": 4,
    "is_shared": true,
    "created_at": "2026-12-04T15:48:31.967066Z",
    "updated_at": "2026-12-04T15:48:31.967066Z",
    "locations": [
      {
        "id": 2,
        "case_id": 2,
        "latitude": 24.8675,
        "longitude": 67.0185,
        "address": "88 Demo River Lane, Sector 2",
        "shared_by_user": true
      }
    ]
  }
]
```
- **Verified Database Row State:**
```json
{
  "db_shared_case_count": 4,
  "case_present_in_response": true
}
```

## Step 4: Suggest Pending Assignment (No Stock Mutation)
- **Request:** `POST /api/assignments/suggest`
```json
{
  "case_id": 5
}
```
- **Response Status:** `200`
```json
{
  "case_id": 5,
  "suggestions": [
    {
      "id": 4,
      "case_id": 5,
      "volunteer_id": 2,
      "resource_id": 5,
      "quantity": 2,
      "status": "pending",
      "approved_by": null,
      "created_at": "2026-12-04T16:13:30.056174Z",
      "resource": {
        "id": 5,
        "name": "Portable Fire Extinguisher",
        "category": "fire",
        "quantity": 20,
        "available_quantity": 18,
        "location": "Demo South Station",
        "updated_at": "2026-12-04T16:12:05.415154Z"
      },
      "volunteer": {
        "id": 2,
        "name": "Demo Volunteer Sam",
        "phone": "+1-555-0142",
        "skills": [
          "search_rescue",
          "fire_safety"
        ],
        "latitude": 24.865,
        "longitude": 67.015,
        "availability": true,
        "status": "available"
      }
    }
  ],
  "note": "Suggestions are created in 'pending' status. A human coordinator must approve before stock or volunteer availability changes."
}
```
- **Verified Database Row State:**
```json
{
  "assignment": {
    "id": 4,
    "status": "pending",
    "approved_by": null,
    "resource_id": 5,
    "quantity": 2,
    "volunteer_id": 2
  },
  "resource_available_quantity_before_approval": 18
}
```

## Step 5: Approve Assignment (Deterministic Stock Decrement)
- **Request:** `POST /api/assignments/4/approve`
```json
null
```
- **Response Status:** `200`
```json
{
  "assignment": {
    "id": 4,
    "case_id": 5,
    "volunteer_id": 2,
    "resource_id": 5,
    "quantity": 2,
    "status": "approved",
    "approved_by": 1,
    "created_at": "2026-12-04T16:13:30.056174Z",
    "resource": {
      "id": 5,
      "name": "Portable Fire Extinguisher",
      "category": "fire",
      "quantity": 20,
      "available_quantity": 16,
      "location": "Demo South Station",
      "updated_at": "2026-12-04T16:13:31.314002Z"
    },
    "volunteer": {
      "id": 2,
      "name": "Demo Volunteer Sam",
      "phone": "+1-555-0142",
      "skills": [
        "search_rescue",
        "fire_safety"
      ],
      "latitude": 24.865,
      "longitude": 67.015,
      "availability": false,
      "status": "assigned"
    }
  },
  "remaining_available_quantity": 16,
  "message": "Assignment approved and inventory updated deterministically."
}
```
- **Verified Database Row State:**
```json
{
  "assignment": {
    "id": 4,
    "status": "approved",
    "approved_by": 1
  },
  "resource_available_quantity_after_approval": 16,
  "volunteer_status": "assigned"
}
```

## Step 6: Verify Chronological Case Timeline
- **Request:** `GET /api/emergency/5/timeline`
```json
null
```
- **Response Status:** `200`
```json
[
  {
    "id": 12,
    "case_id": 5,
    "event_type": "case_created",
    "description": "Emergency case RF-2026-5B8E4A created",
    "created_at": "2026-12-04T16:13:27.173173Z",
    "created_by": "citizen"
  },
  {
    "id": 13,
    "case_id": 5,
    "event_type": "case_shared",
    "description": "Citizen consented to share case RF-2026-5B8E4A with coordinators (including location)",
    "created_at": "2026-12-04T16:13:28.597569Z",
    "created_by": "citizen"
  },
  {
    "id": 14,
    "case_id": 5,
    "event_type": "assignment_suggested",
    "description": "Pending assignment #4 suggested (resource_id=5, qty=2, volunteer_id=2)",
    "created_at": "2026-12-04T16:13:30.464451Z",
    "created_by": "coordinator:1"
  },
  {
    "id": 15,
    "case_id": 5,
    "event_type": "assignment_approved",
    "description": "Assignment #4 approved by coordinator 1 (resource_id=5, qty=2, volunteer_id=2)",
    "created_at": "2026-12-04T16:13:31.841304Z",
    "created_by": "coordinator:1"
  }
]
```
- **Verified Database Row State:**
```json
{
  "db_timeline_event_count": 4,
  "db_event_types_ordered": [
    "case_created",
    "case_shared",
    "assignment_suggested",
    "assignment_approved"
  ]
}
```
