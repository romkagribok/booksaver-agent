---
intent: 054-monitoring-recovery
created: "2026-12-21T01:28:30Z"
---

# Monitoring context

The existing scheduler and private manual requests enter one coordinator. Authenticated
inventory supplies current positive reservations to bounded price checks. Local SQLite
keeps user-scoped history, savings, notices and accounting. The traveler receives private
outcomes. The owner receives only the existing generic operator messages for invitees.

```mermaid
flowchart LR
  Scheduler --> Coordinator
  Traveler --> Coordinator
  Coordinator --> Inventory --> Monitor
  Monitor --> SQLite
  SQLite --> Coordinator
  Coordinator --> Traveler
  Coordinator --> Owner
```
