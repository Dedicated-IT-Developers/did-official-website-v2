# Database backup, restore, rehearsal, and rollback

Never use production or an existing working database as a test target. Use a
separately named disposable schema/file, preserve a verified backup, and
validate the restored application before changing any connection setting.
The safe `.env.example` uses `did_dev`; create that schema locally and verify
the selected target before running database commands.

## SQLite backup and restore check (PowerShell)

Stop application writers first. SQLite's online backup API includes a
consistent view of the database even when the database uses WAL mode. Create
a new private destination; never reuse an existing backup path.

```powershell
$env:SQLITE_SOURCE = (Resolve-Path .\path\to\authorized-source.sqlite3).Path
$env:SQLITE_BACKUP = 'C:\private-backups\did\did-YYYYMMDD-HHMMSS.sqlite3'
$env:SQLITE_RESTORE_CHECK = 'C:\private-backups\did\restore-check.sqlite3'

@'
import os, pathlib, sqlite3
source = pathlib.Path(os.environ['SQLITE_SOURCE'])
backup = pathlib.Path(os.environ['SQLITE_BACKUP'])
restore = pathlib.Path(os.environ['SQLITE_RESTORE_CHECK'])
if backup.exists() or restore.exists():
    raise SystemExit('Refusing to overwrite a backup or restore-check file')
src = sqlite3.connect('file:' + source.as_posix() + '?mode=ro', uri=True)
dst = sqlite3.connect(str(backup))
src.backup(dst)
dst.close(); src.close()
src = sqlite3.connect('file:' + backup.as_posix() + '?mode=ro', uri=True)
dst = sqlite3.connect(str(restore))
src.backup(dst)
dst.close(); src.close()
for path in (backup, restore):
    db = sqlite3.connect(str(path))
    integrity = db.execute('PRAGMA integrity_check').fetchone()[0]
    fk_errors = db.execute('PRAGMA foreign_key_check').fetchall()
    if integrity != 'ok' or fk_errors:
        raise SystemExit(f'Verification failed for {path}')
    print(path, path.stat().st_size, integrity, 'foreign_key_errors=', len(fk_errors))
    db.close()
'@ | python -
```

Compare table names, row counts, primary keys, and important relationships
between the source and restore check before migration. Include user password
hashes and account flags in an internal comparison, but never print them.
Back up uploaded media separately; a database backup does not include files
under `media/`.

## Older SQLite files

The active clean migration history is shared by SQLite and MySQL, but the
project-root SQLite file and saved populated snapshot record the retired
SQLite migration history. Do not run the new `migrate` command on either
file. If one is needed later, make a new online backup, restore it to a new
filename, compare users/permissions/domain rows/media references, and design
a dedicated compatibility migration before switching the application.
The earlier `website.0004_align_sqlite_schema` rehearsal remains historical
evidence only; its source is preserved in the migration archive described in
`database-compatibility.md`.

## MySQL identity and backup gate

Before any MySQL command, set the engine, host, port, schema, and user in the
process environment. Do not print or place the password in a command line.
For a local development target, first confirm the current Django engine, host,
port, database name, and test database from `docs/development.md`. Do not
proceed if the live connection does not match the locally intended server and
schema. Verify the connection returns the expected local server and data
directory:

```sql
SELECT @@hostname, @@port, @@version, DATABASE(), @@datadir;
```

Require a loopback connection; stop if the version, database, server path, or
endpoint does not match. Confirm no application writer is using the target.
MySQL 8.4 has `mysql_native_password` disabled by default; prefer a dedicated
`caching_sha2_password` account for the application.

Create a fresh private logical backup. Never reuse or overwrite an earlier
backup path:

Use an account with the required read privileges and prompt for its password.
For an InnoDB database, `--single-transaction` gives a consistent logical
snapshot for transactional tables:

```powershell
mysqldump --single-transaction --routines --events --triggers --hex-blob `
  --host=127.0.0.1 --port=3306 --user=YOUR_BACKUP_USER -p YOUR_LOCAL_DB `
  --result-file=C:\private-backups\YOUR_LOCAL_DB\backup-YYYYMMDD-HHMMSS.sql
```

Restore the backup into a new schema and verify it. Separately create a blank
schema for the clean-install rehearsal:

```powershell
mysql --host=127.0.0.1 --port=3306 --user=YOUR_TEST_USER -p `
  --execute="CREATE DATABASE local_backup_restore_YYYYMMDD CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
mysql --host=127.0.0.1 --port=3306 --user=YOUR_TEST_USER -p `
  --database=local_backup_restore_YYYYMMDD --execute="source C:/private-backups/YOUR_LOCAL_DB/backup-YYYYMMDD-HHMMSS.sql"
mysql --host=127.0.0.1 --port=3306 --user=YOUR_TEST_USER -p `
  --execute="CREATE DATABASE did_clean_rehearsal_YYYYMMDD CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
```

Compare table definitions, counts, primary keys, foreign keys, migration
history, account flags, permission links, and media references on the restored
copy without printing personal values or hashes. Point Django at the empty
`did_clean_rehearsal_YYYYMMDD` schema and run all migrations, the full tests,
admin creation, checks, and the future-model probe there. Keep the restored
copy separate; do not migrate it as part of the clean-install rehearsal.

## Rollback

Do not reset the working development schema as a routine rollback. Restore a
verified backup into a **new** schema such as
`local_recovered_YYYYMMDD`, compare it, and point a disposable environment at
that schema. Preserve the original schema and backup. A backup with the older
migration history must use the compatibility process in
`database-compatibility.md`, not the clean initial migration history.

## Compatibility and operational checks

- Confirm Python, Django, DID-DJCore, database engine/version, migration
  graph, and applied migration history match the source project.
- Treat media as a separate backup/restore set and check every stored file
  path after restore.
- Review the migration plan before applying it. Do not use `--fake` or
  `--fake-initial` to bypass a schema mismatch.
- For MySQL DDL that may commit statement-by-statement, preserve the failed
  schema and inspect it before restoring a separate backup.
- Keep backup files private, outside version control, and protected by local
  ACLs. Do not put credentials in command arguments or documentation.

