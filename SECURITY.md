# Security and private data

Private state changes use Django sessions, CSRF middleware, server-side scope checks and database transactions. Invitation secrets are generated randomly, stored as SHA-256 digests and accepted once before expiry. Treat a displayed token as a password. Redemption also requires the bound account.

Task owners submit evidence. Only the assigned independent reviewer can approve the latest submission. Members cannot set a task directly to Done. Private pages send no-cache headers. SQLite development transactions use IMMEDIATE mode. PostgreSQL locks invitation and task rows for redemption and review. Login, registration and invitation redemption use shared database attempt counters.

Do not put real confidential data in this internal build. Missing safeguards include recovery and email verification, operational monitoring and tested retention/deletion. Do not publish vulnerability details or credentials in public issues.


## Workspace access matrix

| Access | Scope and actions |
|---|---|
| Owner | Workspace assignments, membership roles, delegation, removal and ownership transfer. |
| Administrator | Workspace assignments, invitations, delegation and removal of non-administrators. |
| Lead | Assign work to current direct reports. Review assignments where designated reviewer. |
| Member | View owned or assigned-for-review tasks. Update owned work and submit evidence. |
| Viewer and restricted guest | Read only personally assigned or review-designated workspace tasks. Both currently share these restrictions. |
| Personal tasks | Available only to the individual account, regardless of workspace role. |

New invitations require the existing registered username. Tokens created before identity binding must be replaced. Removing a member retains historical task and submission records; private workspace access requires a current membership. Security history records invitations, joins, removals, role changes and ownership transfers.

## Authenticator MFA and account closure

Password users can enroll a time-based authenticator under Account. Setup requires the current password and a valid code. Enrollment also gates existing sessions at their next authenticated request. Each time step can be used once. Store the single-use recovery code privately; using it allows the user to replace the authenticator after confirming their password. Enrollment is optional for all roles in this release.

Password users can close their accounts after transferring every owned workspace. Closure deletes personal tasks, profile, recovery address, invitations and session records. Where shared tasks reference the user, the database retains a disabled, pseudonymous identity for historical integrity. Shared submission text may contain personal information entered by its author.
