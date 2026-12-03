# GRIDLINE production configuration

The production workspace runs Django on Vercel with a dedicated Neon Free PostgreSQL database in Singapore. Public sample data remains isolated in the browser. The server receives the database URL from the connected integration. A sensitive Vercel environment variable supplies the stable Django secret.

## Google sign-in

Create a Web application OAuth client in the owner's Google Cloud project. Configure the consent screen and allow the following exact redirect URI:

    https://gridline-team-workspace.vercel.app/auth/google/callback/

Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET on the GRIDLINE project for Production in Vercel. Use a sensitive variable for the secret. Redeploy. The form appears when both are configured. Never add the OAuth client JSON, credentials or environment exports to Git. The callback uses Authlib's OpenID Connect verification. GRIDLINE binds the provider subject to a separate local identity and does not automatically link existing accounts by email.

Verify consent, callback, login persistence and logout using a Google test identity before announcing Google access. An actual Google grant has not been tested.

## Deployment and migrations

Use a development database locally. Run migrations explicitly against the intended target. On an authenticated deployment workstation, the Vercel CLI can inject the connected Production database URL into a one-off migration process:

    vercel env run -e production -- .\.venv\Scripts\python manage.py migrate --noinput

The local migration process uses its own signing key; it does not need to download the production signing secret. Deploy the linked project with the Vercel CLI. Do not share the production database with preview deployments. Hosted rollback requires reviewing migration compatibility. Backup restoration and production rollback drills remain pending.

## Email verification and password recovery

Configure GRIDLINE_SMTP_HOST, GRIDLINE_SMTP_USER, GRIDLINE_SMTP_PASSWORD and GRIDLINE_FROM_EMAIL on the private server. The implementation requires authenticated STARTTLS on port 587. Only configure an authorized free sender. Both routes remain disabled when configuration is incomplete. A password user can verify an address in Account and subsequently request recovery from the sign-in page. Confirmation links expire in 30 minutes.

## MFA key management

Set GRIDLINE_MFA_SECRET to a stable, high-entropy private value before enrollment in production. Keep a protected recovery copy. Changing this key requires a separate re-encryption or re-enrollment procedure. Without an explicit key, encryption derives from the Django signing secret.
