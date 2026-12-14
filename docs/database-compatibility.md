# Database compatibility and migration policy

## Active migration history

The project now has one standard Django migration package per project app:

| App | Active package | Current initial migration |
| --- | --- | --- |
| `users` | `users/migrations/` | `0001_initial.py` |
| `website` | `website/migrations/` | `0001_initial.py` |

`config/settings.py` has no database-specific `MIGRATION_MODULES` override.
SQLite and MySQL therefore use the same model state and migration graph.
Fresh initial migrations are generated from the current models, including
the custom user fields `role` and `is_email_verified`, and the established
`abouts_*` table/column mappings. They create no parallel `website_*` tables
and no import ledger. Django's and DID-DJCore's own migrations remain
installed and are applied normally.

The current model-to-table mapping is:

| Model | Table | Legacy column mapping |
| --- | --- | --- |
| `OrganizationContact` | `abouts_contact` | `phone` uses `number` |
| `SliderPoster` | `abouts_sliderposter` | `image` uses `slider_image` |
| `TeamProfile` | `abouts_team` | `display_name` uses `name`; `bio` uses `objectives`; `public_email` uses `email` |
| `Education` | `abouts_education` | profile FK uses `team_id` |
| `Experience` | `abouts_experience` | profile FK uses `team_id` |
| `PersonalProject` | `abouts_personalproject` | owner/name/link/technologies use `team_id`, `project_name`, `project_link`, `tech_stack` |
| `Project` | `abouts_project` | legacy project columns are retained |
| `ProjectImage` | `abouts_projectimage` | project FK and image path are retained |
| `ProjectRole` | `abouts_projectrole` | existing role table |
| `ProjectContributor` | `abouts_projectdeveloper` | profile FK uses `team_id`; project FK is retained |

`TeamProfile.is_public`, `PersonalProject.is_public`, and `Project.is_public`
default to false for new records. Public contact fields include profile
`public_email`, phone, and address, plus organization contact email, phone,
address, and website; those values render publicly when populated.

## Older database histories

The previous SQLite and MySQL migration branches diverged: their user
initials added `role` and `is_email_verified` in different orders; the old
SQLite website history created default `website_*` tables and a retired
ledger; the old MySQL history adopted legacy `abouts_*` tables and included
a permission-copy migration. These are historical migration records, not
two histories that can be relabeled safely.

The previous migration sources are retained in maintainer-only archives and
are not included in the public source baseline. They are no longer active app
migration packages. Existing SQLite/MySQL
databases and backups with those applied histories must not be pointed at the
new clean graph and migrated directly. Restore/recovery requires an isolated
compatibility workspace and a separately rehearsed bridge or explicit data
conversion. Do not use `--fake`, `--fake-initial`, or edited migration
records as a shortcut. The old `abouts` content type and permission metadata
may also need a deliberate permission mapping when a legacy database is
converted.

The old SQLite duplication came from migrations creating default `website_*`
tables while content already existed in `abouts_*`. Content types for both
app labels are permission metadata; they are not duplicate admin
registrations. The current admin registers the ten `website` models only.

## Database target and current verification boundary

The public `.env.example` uses the fresh local schema `did_dev`; its disposable
test schema is `test_did_dev`. A developer's private `.env` may select another
local target and must be inspected without printing credentials before any
database command. Never point the clean migration history at a production
database or an older database with the retired migration recorder.

The project owner previously reported a fresh MySQL run with all migrations
applied and 61 tests passing without skips or failures. That run tested an
empty schema, not an existing-data upgrade. This agent could not independently
connect to the owner's local MySQL service, so no live server version or
current database migration state is asserted here. No working or production
database was changed.

For MySQL, `config/settings.py` explicitly sets Django's disposable test
database to `test_<DB_NAME>`. This is separate from `DB_NAME`; standard
`manage.py test` creates and drops that test database. See `docs/development.md`
for setup and required schema-scoped test privileges. Do not run the clean
migrations against an older populated database without a separate compatibility
rehearsal.

Clean migration behavior is currently verified on fresh in-memory SQLite:

- `users.0001_initial` and `website.0001_initial` are the only project app
  migration leaves.
- The current custom user and ten `abouts_*` tables are represented in the
  migration state.
- A fresh test schema has no `website_*` domain tables or import ledger.
- Django creates the current website model permissions after migration.
- The full existing suite passes on the clean SQLite migration graph.

An existing-data restore/upgrade rehearsal is still required before any
upgrade that could affect populated databases. The user-reported fresh
MySQL test covers empty-schema migrations and the website suite as it existed
before the demo-data command was added; the new demo tests have not been run
on MySQL. The
Laragon MySQL 8.4.3 server reports `mysql_native_password` disabled by
default. Use a dedicated application/test account with
`caching_sha2_password`; do not change production authentication settings.

## Private backup boundary

Database backups and row-level restore evidence are maintained outside the
public source repository. Historical backup rehearsals do not authorize
applying the new initial migration history to an older database. Keep backup
locations, account values, and row comparisons in private operational
records; use a new disposable restore for each compatibility rehearsal.

## Next migration workflow

1. Write or update a model-change test first.
2. Run `python manage.py makemigrations` and review the generated operation,
   dependency, table/column names, and reversible behavior.
3. Apply it to a fresh disposable MySQL schema and a fresh in-memory SQLite
   database; run the relevant full test suites and checks.
4. Back up and restore any older database separately. Never apply the new
   clean initial history directly to an old migration recorder.
