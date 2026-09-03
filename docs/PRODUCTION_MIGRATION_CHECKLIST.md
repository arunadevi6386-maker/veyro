# Veyro production migration and release checklist

This is preparation only. It does not authorize a PostgreSQL migration, a
Railway change, or a deploy. Run it only after Master PDF Phase 12 and explicit
release approval.

## Evidence already available locally

- PostgreSQL schema v2 is idempotent and its 30 application tables, required
  indexes, foreign keys, and check constraints were verified locally.
- The SQLite-to-PostgreSQL utility was dry-run and apply-verified on the
  disposable `veyro_test` target: counts, preserved IDs/timestamps/ownership,
  foreign keys, duplicate re-apply, sequences, and rollback all passed.
- The measured local mock-load configuration is Gunicorn `gthread`, 2 workers
  x 8 threads, 30-second timeout, with an opt-in per-worker PostgreSQL pool of
  16 exclusive leases. This is local evidence, not a production sizing claim.

## Database preflight

1. Record the approved application revision and final local regression result.
2. Take and verify a restorable backup of the intended production database;
   record its schema version, row counts, and the restore owner.
3. Confirm the target is the intended production database without printing its
   connection string. Never use the disposable test target for production.
4. Initialize the schema v2 process idempotently and verify schema version,
   all required tables/indexes/constraints, and database connectivity.
5. If migrating a SQLite source, first run
   `tools/migrate_sqlite_to_postgresql.py --source-sqlite <path> --dry-run`.
   Review its per-table counts before any apply.
6. Apply only to a reviewed, backed-up target. The utility refuses a non-empty
   target unless the operator explicitly acknowledges it; that acknowledgement
   is not a substitute for backup or count review.
7. Verify source/destination row counts, primary IDs, timestamps, foreign-key
   integrity, conversation/message and attachment ownership joins, and identity
   sequence advancement. Repeat the migration only after duplicate/reapply
   behavior is reviewed.
8. Do not delete the SQLite source during the release window. Preserve it until
   backup restoration and PostgreSQL validation are accepted.

## Storage preflight

`instance/` attachment and generated-file paths are safe for one shared local
filesystem, but not horizontally durable. A multi-worker/multi-instance
production rollout requires configured durable shared object storage, an
explicit retention/cleanup policy, and owner-scoped object access before media
is treated as multi-instance safe.

## Server and environment preflight

1. Start through `Procfile` (`gunicorn -c gunicorn.conf.py app:app`); verify
   the process binds to the platform port and `/health` returns 200 after the
   PostgreSQL `SELECT 1` check.
2. Deliberately configure production Gunicorn workers, threads, timeouts, and
   PostgreSQL pooling. The successful local 2 x 8 / pool-16 setting is an
   evidence-backed starting point for a controlled production measurement,
   not an automatic production default.
   During that measurement, review bounded application/database connection
   counts; investigate latency with an execution plan only when a real query is
   observed to be slow.
3. Keep timeout and graceful-timeout values compatible with bounded provider
   waits. Do not tune them without observed evidence.
4. Use a secret-safe environment checklist: database URL, Flask/session secret,
   approved Google OAuth identifiers/secrets/redirect URI, and only the
   credentials for providers explicitly enabled for the release. Verify names
   and presence without logging values.
5. Preserve the existing live Google OAuth configuration. Do not alter Google
   Cloud settings merely for this checklist.

## Ordered release procedure (not executed here)

1. Backup and restoration verification.
2. Database/schema and migration preflight.
3. Approved deploy.
4. HTTPS `/health` and sanitized startup-log check.
5. PostgreSQL schema/count/foreign-key validation.
6. Auth smoke, including the approved Google path.
7. Normal chat/history smoke using the configured provider path.
8. Owner-scoped attachment and generated-file smoke.
9. Provider fallback/readiness smoke; do not run a load test against live
   providers.
10. Review monitoring/error signals and decide whether rollout continues.
11. If a rollback trigger occurs, follow `ROLLBACK_CHECKLIST.md` before any
    destructive database action.

## Explicit boundaries

- No production migration, Railway change, deployment, or production OAuth
  change was performed by this preparation.
- Local CPU/RAM and mock-provider load telemetry are not Railway telemetry.
- Production migration and release require later explicit approval.
