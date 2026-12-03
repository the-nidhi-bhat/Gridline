# Release decision

**Internal development.** Fresh implementation from an empty Git repository. The earlier historical checkpoint was unavailable. The application uses Django authentication, SQLite for local development and PostgreSQL in production. No previously managed authentication or database was available to extend.

| Area              | Current evidence and limits                                                                                                                                                                  |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Collaboration     | Django integration coverage for five accounts, one-use invites, scoped task visibility, assignment, review, stale submission handling and persisted notifications.                           |
| Public demo       | Separate static board, four views, search, status editor, session-local storage and theme control.                                                                                           |
| Private work      | Database-backed workspace board, team delegation, task progress, evidence, versioned decisions and inbox. Updates from other sessions appear on refresh.                                     |
| Deployment        | Vercel Hobby serves the public board and private Django application. Neon Free stores production records.                                                          |
| Account lifecycle | Username/password and database sessions. Identity-bound invites and per-session revocation are implemented. Email verification and recovery await SMTP. Optional authenticator MFA and password-account closure are implemented; privileged enrollment enforcement remains open.                               |
| Permissions       | Owner, scoped lead and member workflows exist. Administrator, scoped read-only viewer/guest, member removal and access-change history are implemented.                                                       |
| Product depth     | Full projects, events, community/hackathon modules, real AI, attachments, localized interfaces and integrations remain open. The planning preview uses deterministic text. |
| Assurance         | No production security certification, accessibility audit, cross-browser certification, production load measurements, disaster-recovery validation or production acceptance.                 |

The private application is intended for controlled testing. Broader release requires identity lifecycle, abuse protection, operational hardening and independent verification. No percentage score has been established.

## Verification record

- Django integration test passed with five independent sessions.
- Headless Microsoft Edge passed the five-context workflow in 36.338 seconds, including a 390px member viewport, delegated assignments, a blocker, changes requested, resubmission, approval, and all four private board views.
- Initial schema migrations applied successfully. Django system checks and the public JavaScript syntax check passed.
- The hosted landing page returned HTTP 200 and its seed endpoint returned 18 records.
- Browser tests ran locally against an isolated test database. The subsequent hosted authentication check exercised registration, sign-out, sign-in and refresh against Neon.

## Hosted collaboration checkpoint

Five synthetic identities in independent Microsoft Edge contexts completed the live owner → lead → member review flow on Neon PostgreSQL. The check included invitation redemption, blocker reporting, requested changes, resubmission, approval, authenticated refresh, four board views, a profile save, and sign-out. One member used a 390px viewport. The test created synthetic accounts and sample work in the hosted database.

Local regression tests also exercise password rotation invalidating other sessions, shared authentication throttling, private personal tasks, scoped export, invitation revocation, ownership transfer and idempotent overdue notices. The Vercel daily schedule requests midnight UTC (08:00 Singapore); actual trigger time and delivery on a scheduled run are unverified. The Google provider integration awaits owner-issued OAuth credentials. Google consent and live callback remain unverified.

Remaining release gates include a production recovery drill, an independent security and accessibility assessment, email delivery and recovery, MFA, complete roles, identity-bound invitations, and substantial specialized modules from the full specification. Account registration currently permits creation of an independent workspace; joining someone else's workspace requires an invitation.

## December 3 foundation checkpoint

Invitations are bound to an existing recipient account. Previously issued invitations without a recipient must be reissued. Workspace owners can remove members and inspect recent access changes. Account settings support individual session revocation. Existing sessions created before the migration become listed when that session visits Account. The five-context Edge regression passed against isolated local data after the invitation change.

Email verification and password recovery require an authenticated STARTTLS SMTP relay. The local in-memory mailbox test exercised the confirmation and reset flows, including rejection of reused links. Live email delivery and Google OAuth remain unverified.

PostgreSQL CI passed concurrent single-use invitation redemption and pg_dump/pg_restore into a second isolated database using synthetic data. Production customer records were not copied.

## Productivity checkpoint

The private workspace now has project portfolios, dated milestones linked to persisted assignments, task comments with participant notifications, workspace-scoped prerequisites and a unified My Work calendar. Approval checks outstanding prerequisites inside the task transaction. Dependency edits reject cycles. Saved filters belong to the individual and workspace. Weekly workload summaries include open points due during the current week only for members with declared capacity. Owners and administrators see workspace totals by member; leads see their direct reports.

The hosted MFA checkpoint passed five independent browser contexts and a separate live enrollment, challenge, recovery and synthetic-account closure test. Private pages returned no-store, an HTTPS-only CSRF cookie and DENY framing. An unsafe request without a CSRF token returned 403. The production recovery route remained disabled without SMTP.
