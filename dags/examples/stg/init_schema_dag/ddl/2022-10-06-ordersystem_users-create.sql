CREATE TABLE IF NOT EXISTS stg.ordersystem_users(
	id serial PRIMARY KEY NOT NULL,
	object_id varchar NOT NULL,
	object_value text NOT NULL,
	update_ts timestamp NOT NULL 
);

ALTER TABLE stg.ordersystem_users DROP CONSTRAINT IF EXISTS ordersystem_users_object_id_uindex;
ALTER TABLE stg.ordersystem_users ADD CONSTRAINT ordersystem_users_object_id_uindex UNIQUE (object_id);
