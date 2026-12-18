# Supabase setup

NEMI uses two separate Supabase projects. They must never share a database.

| Project | Role | Who writes to it | Migrated by Django |
| --- | --- | --- | --- |
| `nemi-app` | NEMI's own data (requests, events, proofs, registry) | Django | Yes |
| `client-demo` | The client's fake CRM: what NEMI has to erase | Demo seed, then the Supabase connector | **Never** |

## How the separation is enforced

- Only `DATABASE_URL` (`nemi-app`) is in Django's `DATABASES`. `migrate` can only ever touch it.
- `CLIENT_DEMO_DATABASE_URL` is a plain setting. Only the Supabase connector opens it, with
  the `nemi_connector` role below.
- A system check (`connectors.E001`) stops `manage.py` if `CLIENT_DEMO_DATABASE_URL` points to
  the same database as `DATABASE_URL`.

## 1. `nemi-app`: the Django database

1. Create the Supabase project `nemi-app` (EU region).
2. In **Connect**, copy the **Session pooler** connection string. It works over IPv4, which most
   hosting platforms need. Avoid the transaction pooler (port 6543): Django keeps connections
   open and relies on session features.
3. Put it in `.env`:

   ```
   DATABASE_URL=postgresql://postgres.<nemi-app-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres
   ```

4. Apply the migrations and check:

   ```bash
   uv run python app/manage.py migrate
   uv run python app/manage.py showmigrations
   ```

SSL is required by default (`DATABASE_SSLMODE=require`). Connections are reused for 60 seconds
(`DATABASE_CONN_MAX_AGE`) with health checks.

## 2. `client-demo`: least-privilege connector role

The tables (`crm.customers`, `crm.orders`, `crm.newsletter_subscriptions`) and their seed come
from the demo data (`demo/client_demo/`, J2). They live in the `crm` schema, which the Supabase
Data API does not expose: the project's API keys cannot reach them. Once they exist, run this in
the SQL editor of `client-demo`, with a strong password of your own:

```sql
-- Login role used only by NEMI's Supabase connector.
create role nemi_connector with login password '<strong-password>'
  nosuperuser nocreatedb nocreaterole noinherit;

-- Read and delete on the client's tables, nothing else: no insert, no update, no DDL.
grant usage on schema crm to nemi_connector;
grant select, delete on crm.customers, crm.orders, crm.newsletter_subscriptions
  to nemi_connector;
```

Row level security is not enabled on these tables, so no policy is needed. Without UPDATE, the
connector cannot use `select ... for update`: its DELETE statements lock the rows themselves.

Then set, through the session pooler of `client-demo` (SSL is required by default,
`CLIENT_DEMO_DATABASE_SSLMODE=require`):

```
CLIENT_DEMO_DATABASE_URL=postgresql://nemi_connector.<client-demo-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres
```

### Check that the separation holds

In the SQL editor of `client-demo`, this must return no rows (no Django table):

```sql
select table_name from information_schema.tables
where table_schema = 'public' and (table_name like 'django_%' or table_name like 'auth_%');
```

And `nemi_connector` must only read and delete (expected: `t, t, f, f`):

```sql
select has_table_privilege('nemi_connector', 'crm.customers', 'SELECT'),
       has_table_privilege('nemi_connector', 'crm.customers', 'DELETE'),
       has_table_privilege('nemi_connector', 'crm.customers', 'INSERT'),
       has_table_privilege('nemi_connector', 'crm.customers', 'UPDATE');
```

### Test the connector locally

The connector tests run against a scratch Postgres database, never `client-demo`. They create
the `crm` tables and a `nemi_connector_test` role with the grants above:

```bash
docker run -d --rm --name nemi-pg -e POSTGRES_PASSWORD=pw -p 55432:5432 postgres:16
docker exec nemi-pg psql -U postgres -c "create database client_demo"
CLIENT_DEMO_TEST_DATABASE_URL='postgresql://postgres:pw@127.0.0.1:55432/client_demo?sslmode=disable' \
  uv run pytest app/connectors
```

Without `CLIENT_DEMO_TEST_DATABASE_URL`, these tests are skipped.
