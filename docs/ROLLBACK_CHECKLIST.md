# Veyro rollback checklist

This is a future-production procedure, not evidence that a deployment or
rollback has been performed. Never use production as the first place to test a
change.

## Before deployment

Record the current and proposed revisions, timestamp, schema version, approved
environment changes, known-good regression, and verified backup/restore
reference. Confirm `/health`, auth, normal chat, owner-scoped attachments,
admin authorization, and sanitized logs.

The PostgreSQL schema/migration path has local disposable-target evidence, but
every production migration still needs its own backup, count/FK validation,
compatibility decision, and explicit approval.

## Rollback triggers

Stop rollout and investigate on startup failure, repeated unexpected 5xxs,
database/auth failures, cross-user exposure, persistence corruption, broken
history/attachments, a provider retry/rate-limit loop, severe latency
regression, or secret exposure. Security or owner-isolation failures require
immediate rollback.

## Application rollback

1. Stop further rollout and retain only sanitized operational evidence.
2. Restore/redeploy the last known-good application revision and prior approved
   environment configuration.
3. Restart through the known-good Gunicorn configuration.
4. Recheck `/health`, login/signup, chat/history, attachments, settings, admin
   authorization, isolation, and provider fallback.

Do not use destructive Git commands on local WIP.

## Database rollback

1. Freeze further writes if the incident requires it and record the migration
   state without exposing credentials.
2. Prefer rolling back the application first when the schema is backward
   compatible.
3. Restore database data only from the verified pre-migration backup and only
   under the approved incident procedure.
4. Never run a destructive schema/data rollback without a tested restoration
   path, owner approval, and count/FK/sequence validation afterward.

## Provider rollback

Disable user routing/readiness for an unhealthy new provider, retain existing
healthy providers, restore the previous routing configuration, and verify one
normal chat. Do not log credentials, Authorization headers, prompt bodies,
responses, or hidden reasoning.

## Post-rollback evidence

Record trigger, affected revision, database/provider/user impact, rollback
version, validation outcome, and follow-up work. Verify monitoring returns to
the known-good range. Do not store secrets in the incident record.

## Current boundary

No Railway or production rollback was exercised during local Pre-Master work.
