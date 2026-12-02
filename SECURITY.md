# Security and private data

Private state changes use Django sessions, CSRF middleware, server-side scope checks and database transactions. Invitation secrets are generated randomly, stored as SHA-256 digests and accepted once before expiry. Treat a displayed token as a password. Anyone who obtains it can redeem it.

Task owners submit evidence. Only the assigned independent reviewer can approve the latest submission. Members cannot set a task directly to Done. Private pages send no-cache headers. SQLite transactions use IMMEDIATE mode to serialize dependent writes.

Do not put real confidential data in this internal build. Missing safeguards include distributed rate limiting, recovery and email verification, operational monitoring and tested retention/deletion. Do not publish vulnerability details or credentials in public issues.

