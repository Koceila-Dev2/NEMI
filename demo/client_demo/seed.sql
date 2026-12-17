-- Demo data of the client-demo database: 20 customer records that match the
-- 20 test emails (see demo/README.md for who is who).
-- Run schema.sql first. Replayable: every run leaves the exact same state
-- (same rows, same ids, same next ids), which also undoes a demo erasure.

begin;

truncate crm.newsletter_subscriptions, crm.orders, crm.customers restart identity;

insert into crm.customers (id, email, first_name, last_name, phone, city, created_at) values
    (1,  'camille.martin@example.com',  'Camille', 'Martin',   '+33639981001',  'Lyon',        '2024-03-12 09:24:00+00'),
    (2,  'lucas.bernard@example.com',   'Lucas',   'Bernard',  '+33639981002',  'Paris',       '2023-11-05 17:02:00+00'),
    (3,  'emma.dubois@example.com',     'Emma',    'Dubois',   '+33639981003',  'Bordeaux',    '2024-06-21 07:15:00+00'),
    (4,  'hugo.thomas@example.com',     'Hugo',    'Thomas',   null,            'Nantes',      '2025-01-08 13:40:00+00'),
    (5,  'chloe.robert@example.com',    'Chloé',   'Robert',   '+33639981005',  'Lille',       '2025-04-02 09:11:00+00'),
    (6,  'nathan.petit@example.com',    'Nathan',  'Petit',    '+33639981006',  'Toulouse',    '2023-09-30 18:45:00+00'),
    (7,  'sarah.cohen@example.com',     'Sarah',   'Cohen',    '+447700900101', 'London',      '2024-10-14 14:30:00+00'),
    (8,  'daniel.walker@example.com',   'Daniel',  'Walker',   '+447700900102', 'Manchester',  '2025-02-19 08:05:00+00'),
    (9,  'julien.moreau@example.com',   'Julien',  'Moreau',   '+33639981009',  'Marseille',   '2023-05-17 10:00:00+00'),
    (10, 'julien.moreau@example.com',   'Julien',  'Moreau',   null,            'Marseille',   '2025-07-03 17:20:00+00'),
    (11, 'monique.lefevre@example.com', 'Monique', 'Lefèvre',  '+33639981011',  'Rennes',      '2024-01-25 09:00:00+00'),
    (12, 'olivia.brown@example.com',    'Olivia',  'Brown',    '+447700900112', 'Bristol',     '2024-08-09 11:45:00+00'),
    (13, 'lea.garcia@example.com',      'Léa',     'Garcia',   '+33639981013',  'Montpellier', '2025-03-28 16:10:00+00'),
    (14, 'antoine.roux@example.com',    'Antoine', 'Roux',     '+33639981014',  'Strasbourg',  '2024-05-06 07:30:00+00'),
    (15, 'ines.fontaine@example.com',   'Inès',    'Fontaine', '+33639981015',  'Nice',        '2023-12-11 14:55:00+00'),
    (16, 'mark.evans@example.com',      'Mark',    'Evans',    '+447700900116', 'Leeds',       '2025-05-22 05:50:00+00'),
    (17, 'manon.girard@example.com',    'Manon',   'Girard',   '+33639981017',  'Grenoble',    '2024-09-03 10:25:00+00'),
    (18, 'paul.mercier@example.com',    'Paul',    'Mercier',  null,            'Dijon',       '2025-06-14 08:05:00+00'),
    (19, 'zoe.lambert@example.com',     'Zoé',     'Lambert',  '+33639981019',  'Angers',      '2024-02-29 20:00:00+00'),
    (20, 'thomas.fabre@example.com',    'Thomas',  'Fabre',    '+33639981020',  'Tours',       '2023-07-07 05:07:00+00');

insert into crm.orders (id, customer_id, reference, ordered_at, total_cents, currency, status, shipping_address) values
    (1,  1,  'ORD-2024-0112', '2024-03-12 09:40:00+00', 4590,  'EUR', 'delivered', '14 rue des Tanneurs, 69002 Lyon'),
    (2,  1,  'ORD-2025-0341', '2025-10-02 17:05:00+00', 12900, 'EUR', 'shipped',   '14 rue des Tanneurs, 69002 Lyon'),
    (3,  2,  'ORD-2023-0458', '2023-11-05 17:20:00+00', 2990,  'EUR', 'delivered', '8 avenue Parmentier, 75011 Paris'),
    (4,  3,  'ORD-2024-0187', '2024-06-21 07:30:00+00', 5980,  'EUR', 'delivered', '27 cours Victor Hugo, 33000 Bordeaux'),
    (5,  3,  'ORD-2024-0266', '2024-09-14 12:10:00+00', 1890,  'EUR', 'refunded',  '27 cours Victor Hugo, 33000 Bordeaux'),
    (6,  3,  'ORD-2025-0402', '2025-11-20 19:45:00+00', 7450,  'EUR', 'paid',      '27 cours Victor Hugo, 33000 Bordeaux'),
    (7,  6,  'ORD-2023-0391', '2023-09-30 18:50:00+00', 3490,  'EUR', 'delivered', '5 rue Alsace-Lorraine, 31000 Toulouse'),
    (8,  7,  'ORD-2024-0298', '2024-10-14 14:35:00+00', 8900,  'EUR', 'delivered', '22 Camden Road, London NW1 9DP'),
    (9,  7,  'ORD-2025-0377', '2025-10-28 10:00:00+00', 4200,  'EUR', 'shipped',   '22 Camden Road, London NW1 9DP'),
    (10, 8,  'ORD-2025-0215', '2025-02-19 08:20:00+00', 2500,  'EUR', 'delivered', '41 Oldham Street, Manchester M1 1JG'),
    (11, 9,  'ORD-2023-0204', '2023-05-17 10:15:00+00', 6490,  'EUR', 'delivered', '19 rue Paradis, 13001 Marseille'),
    (12, 9,  'ORD-2024-0055', '2024-01-30 16:40:00+00', 3150,  'EUR', 'delivered', '19 rue Paradis, 13001 Marseille'),
    (13, 11, 'ORD-2024-0071', '2024-01-25 09:20:00+00', 5600,  'EUR', 'delivered', '10 rue de la Monnaie, 35000 Rennes'),
    (14, 13, 'ORD-2025-0189', '2025-03-28 16:20:00+00', 2290,  'EUR', 'delivered', '7 rue Foch, 34000 Montpellier'),
    (15, 13, 'ORD-2025-0420', '2025-12-01 11:30:00+00', 9990,  'EUR', 'paid',      '7 rue Foch, 34000 Montpellier'),
    (16, 14, 'ORD-2024-0143', '2024-05-06 07:45:00+00', 4750,  'EUR', 'delivered', '2 quai des Bateliers, 67000 Strasbourg'),
    (17, 15, 'ORD-2023-0512', '2023-12-11 15:10:00+00', 3990,  'EUR', 'delivered', '30 avenue Jean Médecin, 06000 Nice'),
    (18, 17, 'ORD-2025-0433', '2025-12-08 09:00:00+00', 6200,  'EUR', 'shipped',   '11 rue Lesdiguières, 38000 Grenoble'),
    (19, 19, 'ORD-2024-0098', '2024-02-29 20:15:00+00', 1590,  'EUR', 'delivered', '4 rue Lenepveu, 49100 Angers'),
    (20, 20, 'ORD-2023-0287', '2023-07-07 05:30:00+00', 2750,  'EUR', 'delivered', '9 rue Nationale, 37000 Tours'),
    (21, 20, 'ORD-2025-0398', '2025-11-12 13:25:00+00', 4400,  'EUR', 'delivered', '9 rue Nationale, 37000 Tours');

insert into crm.newsletter_subscriptions (id, customer_id, list_name, subscribed_at) values
    (1,  1,  'weekly_deals', '2024-03-12 09:41:00+00'),
    (2,  2,  'weekly_deals', '2023-11-05 17:21:00+00'),
    (3,  4,  'new_arrivals', '2025-01-08 13:42:00+00'),
    (4,  6,  'weekly_deals', '2023-09-30 18:51:00+00'),
    (5,  6,  'new_arrivals', '2024-04-18 12:00:00+00'),
    (6,  7,  'weekly_deals', '2024-10-14 14:36:00+00'),
    (7,  10, 'weekly_deals', '2025-07-03 17:21:00+00'),
    (8,  12, 'new_arrivals', '2024-08-09 11:46:00+00'),
    (9,  15, 'weekly_deals', '2023-12-11 15:11:00+00'),
    (10, 16, 'new_arrivals', '2025-05-22 05:52:00+00'),
    (11, 20, 'weekly_deals', '2023-07-07 05:31:00+00');

-- Generated ids continue after the seeded ones, for records added later
-- (the reset script adds the jury's own record).
select setval(pg_get_serial_sequence('crm.customers', 'id'), (select max(id) from crm.customers));
select setval(pg_get_serial_sequence('crm.orders', 'id'), (select max(id) from crm.orders));
select setval(pg_get_serial_sequence('crm.newsletter_subscriptions', 'id'), (select max(id) from crm.newsletter_subscriptions));

commit;
