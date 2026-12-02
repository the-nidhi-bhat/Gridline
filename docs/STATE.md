# Release decision

**Internal development.** Fresh implementation from an empty Git repository. The earlier historical checkpoint was unavailable. The new application uses Django authentication and relational migrations with SQLite. No previously managed authentication or database was available to extend.

| Area              | Current evidence and limits                                                                                                                                                                  |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Collaboration     | Django integration coverage for five accounts, one-use invites, scoped task visibility, assignment, review, stale submission handling and persisted notifications.                           |
| Public demo       | Separate static board, four views, search, status editor, session-local storage and theme control.                                                                                           |
| Private work      | Database-backed workspace board, team delegation, task progress, evidence, versioned decisions and inbox. Updates from other sessions appear on refresh.                                     |
| Deployment        | Vercel Hobby hosts public assets. The private application requires a persistent database and a separately configured HTTPS runtime.                                                          |
| Account lifecycle | Username/password and database sessions. Email verification, recovery, MFA, identity-bound invites, device revocation and account export/deletion remain open.                               |
| Permissions       | Owner, scoped lead and member workflows exist. Admin, viewer, guest, ownership transfer, member removal and audit history remain open.                                                       |
| Product depth     | Full projects, events, community/hackathon modules, scheduled digest, real AI, attachments, localized interfaces and integrations remain open. The planning preview uses deterministic text. |
| Assurance         | No production security certification, accessibility audit, cross-browser certification, production load measurements, disaster-recovery validation or production acceptance.                 |

The private application is intended for controlled testing. Broader release requires identity lifecycle, abuse protection, operational hardening and independent verification. No percentage score has been established.

## Verification record

- Django integration test passed with five independent sessions.
- Headless Microsoft Edge passed the five-context workflow in 36.338 seconds, including a 390px member viewport, delegated assignments, a blocker, changes requested, resubmission, approval, and all four private board views.
- Initial schema migrations applied successfully. Django system checks and the public JavaScript syntax check passed.
- The hosted landing page returned HTTP 200 and its seed endpoint returned 18 records.
- Browser tests ran locally against an isolated test database. The public deployment does not host private accounts or a database.
