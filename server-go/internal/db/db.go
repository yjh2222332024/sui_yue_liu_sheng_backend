package db

import (
	"context"
	"database/sql"
	"log"
	"xiangyinben-go/ent"
	"xiangyinben-go/internal/config"

	"entgo.io/ent/dialect"
	entsql "entgo.io/ent/dialect/sql"
	_ "github.com/lib/pq"
	_ "modernc.org/sqlite"
)

func NewClient(cfg *config.Config) *ent.Client {
	var drv *entsql.Driver

	if cfg.DatabaseURL != "" {
		log.Printf("Connecting to PostgreSQL...")
		db, err := sql.Open("postgres", cfg.DatabaseURL)
		if err != nil {
			log.Fatalf("failed opening connection to postgres: %v", err)
		}
		if err := db.Ping(); err != nil {
			log.Fatalf("failed pinging postgres: %v", err)
		}
		drv = entsql.OpenDB(dialect.Postgres, db)
	} else {
		log.Printf("Connecting to SQLite at %s...", cfg.DBPath)
		db, err := sql.Open("sqlite", cfg.DBPath+"?_journal_mode=WAL&_busy_timeout=5000")
		if err != nil {
			log.Fatalf("failed opening connection to sqlite: %v", err)
		}
		db.SetMaxOpenConns(1)
		if _, err := db.Exec("PRAGMA foreign_keys = ON; PRAGMA journal_mode = WAL; PRAGMA busy_timeout = 5000;"); err != nil {
			log.Fatalf("failed to configure sqlite: %v", err)
		}
		drv = entsql.OpenDB(dialect.SQLite, db)
	}

	client := ent.NewClient(ent.Driver(drv))

	// Auto migrate schema
	if err := client.Schema.Create(context.Background()); err != nil {
		log.Fatalf("failed creating schema resources: %v", err)
	}

	return client
}
