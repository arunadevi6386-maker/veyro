# Veyro local PostgreSQL runbook

This runbook is local-only. It does not authorize a production, Railway, credential, or PostgreSQL-server configuration change.

## Expected configuration

The local application role and `DATABASE_URL` are supplied by the human managing PostgreSQL. Veyro never prints that URL. Once it is present in the process environment, startup selects PostgreSQL, applies the idempotent versioned schema, and fails safely if initialization cannot complete.

Verify only after the human has configured access:

```powershell
python -c "import database; connection=database.connect_db(); connection.execute('SELECT 1'); connection.close(); print(database.database_backend_readiness())"
```

The output must not be copied with secret environment values. Run the SQLite regression separately with `DATABASE_URL` absent.

## SQLite migration

Always start with a dry run; it reads the SQLite source but does not connect to or alter PostgreSQL:

```powershell
python tools/migrate_sqlite_to_postgresql.py --source-sqlite .\chat_history.db --dry-run
```

After reviewing table counts and taking a source backup, apply only to an approved local target:

```powershell
python tools/migrate_sqlite_to_postgresql.py --source-sqlite .\chat_history.db --apply
```

The utility preserves IDs and timestamps, orders tables by foreign-key dependency, uses one transaction, rolls back target changes on error, synchronizes identity sequences, and refuses a non-empty target unless `--acknowledge-target-data` is provided. It never alters the SQLite source.

## Verification and rollback

Run PostgreSQL-focused tests, a two-user application smoke test, then the deterministic load harness. If any result is wrong, stop the app, inspect sanitized diagnostics, roll the local target back from its verified backup, and leave the SQLite source unchanged. See `ROLLBACK_CHECKLIST.md` for the broader release procedure.
