## Список полей, необходимых для витрины:

- id (идентификатор)
- courier_id (id курьера)
- courier_name (фио курьера)
- settlement_year (год отчёта)
- settlement_month (месяц отчёта)
- orders_count (количество заказов)
- orders_total_sum (общая стоимость заказов)
- rate_avg (средний рейтинг курьера)
- order_processing_fee (комиссия компании)
- courier_order_sum (оплата заказа курьеру, в зависимости от его рейтинга)
- courier_tips_sum (сумма чаевых курьеру)
- courier_reward_sum (итоговая сумма для перечисления курьеру)

## Список таблиц в слое DDS, откуда возьмём поля для витрины: 

Есть уже в хранилище:

в dds.dm_timestamps уже есть `year`, `month`;
в dds.dm_orders уже есть `order_key`;
в dds.fct_product_sales уже есть `order_id`, `count`, `total_sum`

Нужно будет создать:

dds.dm_couriers, где буду поля `id`, `courier_id`, `courier_name`;
dds.fct_deliveries, где будут поля `id`, `order_id`, `courier_id`, `rate`, `tip_sum`, `order_ts`, `delivery_ts` 

## Из API забираем следующее:

из /couriers: `_id`, `name`;
из /deliveries: `order_id`, `courier_id`, `order_ts`, `delivery_ts`, `rate`, `tip_sum`

