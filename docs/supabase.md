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

The tables (`customers`, `orders`, `newsletter_subscriptions`) and their seed come from the demo
data (`demo/`). Once they exist, run this in the SQL editor of `client-demo`, with a strong
password of your own:

```sql
-- Login role used only by NEMI's Supabase connector.
create role nemi_connector with login password '<strong-password>'
  nosuperuser nocreatedb nocreaterole noinherit;

-- Read and delete on the client's tables, nothing else: no insert, no update, no DDL.
grant usage on schema public to nemi_connector;
grant select, delete on public.customers, public.orders, public.newsletter_subscriptions
  to nemi_connector;

-- If row level security is enabled on these tables, let the connector see and delete rows.
-- (anon and authenticated keep no access through the API.)
create policy nemi_connector_select on public.customers for select to nemi_connector using (true);
create policy nemi_connector_delete on public.customers for delete to nemi_connector using (true);
create policy nemi_connector_select on public.orders for select to nemi_connector using (true);
create policy nemi_connector_delete on public.orders for delete to nemi_connector using (true);
create policy nemi_connector_select on public.newsletter_subscriptions
  for select to nemi_connector using (true);
create policy nemi_connector_delete on public.newsletter_subscriptions
  for delete to nemi_connector using (true);
```

Then set, through the session pooler of `client-demo`:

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
select has_table_privilege('nemi_connector', 'public.customers', 'SELECT'),
       has_table_privilege('nemi_connector', 'public.customers', 'DELETE'),
       has_table_privilege('nemi_connector', 'public.customers', 'INSERT'),
       has_table_privilege('nemi_connector', 'public.customers', 'UPDATE');
```
