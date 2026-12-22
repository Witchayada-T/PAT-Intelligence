ALTER TABLE news_links ADD COLUMN initial_date TEXT;
--> statement-breakpoint
ALTER TABLE collection ADD COLUMN revised INTEGER NOT NULL DEFAULT 0;
