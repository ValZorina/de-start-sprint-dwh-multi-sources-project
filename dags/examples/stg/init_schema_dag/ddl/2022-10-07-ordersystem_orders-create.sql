CREATE TABLE IF NOT EXISTS stg.ordersystem_orders(
	id serial PRIMARY KEY NOT NULL,
	object_id varchar NOT NULL,
	object_value text NOT NULL,
	update_ts timestamp NOT NULL 
);

ALTER TABLE stg.ordersystem_orders DROP CONSTRAINT IF EXISTS ordersystem_orders_object_id_uindex;
ALTER TABLE stg.ordersystem_orders ADD CONSTRAINT ordersystem_orders_object_id_uindex UNIQUE (object_id);