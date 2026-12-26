# Go-live checklist

What it takes to put ResuBoost AI on the internet. The code is ready for these steps;
nothing here has been done yet. Setting names only: put the values in the hosts'
secret stores, never in this repo. [`.env.example`](../.env.example) explains each one.

## 1. Decide

- **Domain.** The site and the API must share one, for example `app.example.com` and
  `api.example.com`. The sign-in cookie is set by the API and read by the site, so two
  unrelated addresses (a `vercel.app` site with an API elsewhere) cannot stay signed in.
- **AI provider.** `mock` returns canned text and must not go live.
- **Terms and privacy pages.** The sign-in page links to `/terms` and `/privacy`, which do not
  exist yet. Their text is a legal decision.

## 2. Database

1. Create a Postgres database. `postgres://` and `postgresql://` addresses both work.
2. Apply the migrations: `cd backend && uv run alembic upgrade head`.
   `backend/Dockerfile.staging` does this itself each time it starts. With `DEBUG=false`
   the app never creates tables on its own.

## 3. Backend (`backend/Dockerfile.staging`)

Run **one** instance with one worker: the job and email schedulers live in the process,
so a second one would send every reminder twice.

| Setting | Needed | Note |
|---|---|---|
| `SECRET_KEY` | yes | Long and random; the example value is refused at start |
| `DATABASE_URL` | yes | From step 2 |
| `APP_URL` | yes | The site's address; used in emails and Stripe redirects |
| `CORS_ORIGINS` | yes | JSON list holding the site's address |
| `COOKIE_DOMAIN` | yes | The shared parent domain, starting with a dot |
| `DEBUG` | yes | `false` |
| `TRUST_PROXY_HEADERS` | yes | `true` behind a host's proxy, or all visitors share one rate limit |
| `LLM_PROVIDER` and its key (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or `GOOGLE_API_KEY`) | yes | Set a spending limit with the provider too |
| `REDIS_URL` | no | Keeps rate limits across restarts |
| `SENTRY_DSN`, `SENTRY_ENVIRONMENT` | no | Error reports |

The audit log is a SQLite file at `AUDIT_DATABASE_PATH`; mount a disk there to keep it.

## 4. Frontend (`frontend/Dockerfile`, or any Next.js host with `frontend` as the root)

These are written into the pages at **build** time, so changing one means a new build.

| Setting | Needed | Note |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | yes | The API's address |
| `NEXT_PUBLIC_SHOW_DEMO_CREDENTIALS` | leave out | Shows a demo login on the sign-in page |

## 5. Email (optional; off by default)

1. Verify the sending domain at Resend.
2. Set `RESEND_API_KEY`, `FROM_EMAIL` and `ENABLE_EMAIL=true`.

## 6. Payments (optional; off by default, and the pricing page says so)

1. In Stripe, create one Pro product with a monthly and an annual price. The pricing
   page shows $15 a month, or $12 a month billed yearly.
2. Add a webhook to `/api/billing/webhook` on the API for `checkout.session.completed`,
   `customer.subscription.updated`, `customer.subscription.deleted` and
   `invoice.payment_failed`, and turn on the customer portal.
3. Set `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRO_MONTHLY_PRICE_ID`,
   `STRIPE_PRO_ANNUAL_PRICE_ID` and `ENABLE_BILLING=true`. This also switches on the
   free tier's limits.
4. Buy, change and cancel a plan with Stripe's test keys before using live ones.

## 7. Check

- `/health` on the API answers 200 (503 means the database is unreachable).
- Register, sign out, sign in, upload a resume, score it, generate a cover letter, move a
  job across the board, delete the account.

## Known gaps

- There is no "forgot password" flow; a locked-out user needs the operator.
- The browser extension talks to `http://localhost:8000`. For the live API, change the
  address as [its README](../extension/README.md) says and add it to `host_permissions`.
