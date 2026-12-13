# Project Plan — Smart Complaint System

- **Team Members**: `000` (Edit teammate names, USNs, and assigned owners before final submission)
- **Project Board Tool**: Trello / OpenProject / GitHub Projects (`000` — paste live board URL here)

## 1. Work Breakdown Structure (WBS)
1. **1.0 Initiation & Requirements**
   - 1.1 Problem identification, scope & stakeholders
   - 1.2 Functional/non-functional requirements & database ER modeling
2. **2.0 Planning & Environment Setup**
   - 2.1 Process model selection (Iterative & Incremental)
   - 2.2 Repository setup, `.gitignore`, board creation & task allocation
3. **3.0 Software Design**
   - 3.1 DFD Level 0, Level 1, Level 2 & Data Dictionary
   - 3.2 UML Sequence Diagram & 3-Tier Architecture Diagram
4. **4.0 Implementation (Iterative Increments)**
   - 4.1 Iteration 1: Auth, MySQL schema, student complaint submission & admin status update
   - 4.2 Iteration 2: Priority, file attachments, peer support (`migrate_002`)
   - 4.3 Iteration 3: 8-table 3NF normalization, staff assignment, status history, feedback & Chart.js analytics (`migrate_003` / `db_setup.py`)
   - 4.4 Iteration 4: Session authorization, admin invite code, privacy consent & security hardening
5. **5.0 Verification, Ethics & Documentation**
   - 5.1 End-to-end API/UI testing & ethical risk review
   - 5.2 Final CCA report, presentation slides & oral demonstration

## 2. Task Allocation & Schedule (Sample 4-Week Plan)

| Task ID | Task Description | Owner | Duration | Priority | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| T1 | Problem statement, requirements & stakeholder analysis | `000` | Days 1–3 | High | Done |
| T2 | Iterative process model & project board setup | `000` | Days 3–5 | High | Done |
| T3 | MySQL 8-table schema (`init_db.sql`, `db_setup.py`) | `000` | Days 6–10 | High | Done |
| T4 | Flask REST APIs, file uploads & SMTP notifications (`app.py`) | `000` | Days 8–15 | High | Done |
| T5 | Frontend UI templates, CSS & Chart.js dashboard (`templates/`, `static/`) | `000` | Days 10–18 | High | Done |
| T6 | Session security, admin invite gate, consent & `.gitignore` | `000` | Days 19–21 | High | Done |
| T7 | DFD 0/1/2, Sequence, Architecture diagrams & Data Dictionary | `000` | Days 21–24 | Medium | Done |
| T8 | Ethics review, CCA report PDF & team presentation prep | `000` | Days 24–28 | High | In Progress |

## 3. Milestones & Risks

### Milestones
- **M1 (Day 5)**: Requirements finalized & process model approved.
- **M2 (Day 14)**: Core backend & 8-table database operational.
- **M3 (Day 21)**: Full UI, analytics, and security hardening complete.
- **M4 (Day 28)**: Design models, CCA report, and live demo ready.

### Risk Register
| Risk | Likelihood | Impact | Mitigation |
| :--- | :--- | :--- | :--- |
| Hardcoded credentials leaked in Git | Medium | High | Store secrets in environment variables; use `.gitignore` and rotate passwords. |
| Unauthorized admin registration or API spoofing | Medium | High | Gate admin registration with `ADMIN_INVITE_CODE` and enforce Flask session + role decorators. |
| Schema drift across teammates' machines | Medium | Medium | Maintain `init_db.sql` + idempotent `ensure_schema()` in `db_setup.py`. |
| SMTP failure blocking complaint resolution | Low | Low | Catch email exceptions gracefully in `send_resolution_email()` and log warnings. |
