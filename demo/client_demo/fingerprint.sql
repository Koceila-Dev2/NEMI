-- Fingerprint of the client-demo data: the same hash means the same state.
-- Run it, replay seed.sql, run it again: the hash must not change.
-- Time zone, date style and collation are pinned so every client gets the same hash.

set datestyle = 'ISO, YMD';
set timezone = 'UTC';

select
    (select count(*) from crm.customers)                as customers,
    (select count(*) from crm.orders)                   as orders,
    (select count(*) from crm.newsletter_subscriptions) as newsletter_subscriptions,
    md5(string_agg(line, E'\n' order by line collate "C")) as fingerprint
from (
    select 'customers ' || c::text from crm.customers c
    union all
    select 'orders ' || o::text from crm.orders o
    union all
    select 'newsletter_subscriptions ' || n::text from crm.newsletter_subscriptions n
    union all
    select 'next_ids ' || concat_ws(
        ',',
        pg_sequence_last_value(pg_get_serial_sequence('crm.customers', 'id')::regclass),
        pg_sequence_last_value(pg_get_serial_sequence('crm.orders', 'id')::regclass),
        pg_sequence_last_value(pg_get_serial_sequence('crm.newsletter_subscriptions', 'id')::regclass)
    )
) as data (line);
