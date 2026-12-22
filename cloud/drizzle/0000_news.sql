CREATE TABLE news_links (
  url TEXT PRIMARY KEY,
  source TEXT NOT NULL,
  title TEXT NOT NULL,
  date TEXT NOT NULL,
  topic TEXT NOT NULL,
  pat INTEGER NOT NULL
);
--> statement-breakpoint
CREATE INDEX news_date ON news_links(date DESC);
--> statement-breakpoint
CREATE TABLE collection (
  id INTEGER PRIMARY KEY,
  started INTEGER NOT NULL,
  finished INTEGER,
  success INTEGER,
  details TEXT
);
