ALTER TABLE collection ADD COLUMN depth INTEGER NOT NULL DEFAULT 50;
--> statement-breakpoint
ALTER TABLE collection ADD COLUMN added INTEGER NOT NULL DEFAULT 0;
--> statement-breakpoint
ALTER TABLE collection ADD COLUMN app_sync INTEGER;
