# Development handoff

Verified on 2026-12-14. Start with [README.md](../README.md), the
[developer setup](development.md), [AGENTS.md](../AGENTS.md), the
[feature inventory](feature-inventory.md), and the [roadmap](roadmap.md).

## Project and package

- This is the existing DiD Official Website v2 project with the restored
  public templates and local Tailwind/static assets.
- Dependencies pin the published `did-djcore[redis]==1.1.0` release in both
  `requirements.txt` and `requirements-lock.txt`; the lock also pins
  `django-redis==7.0.0` and `redis==7.1.0` for production cache imports. The
  installed environment reports Django 6.1.4 and DID-DJCore 1.1.0, but does
  not yet have the Redis extra installed. Package integration boundaries,
  documentation lookup, installation, and update steps are in the
  [DID-DJCore project guide](did-djcore.md).
- DID-DJCore supplies shared session authentication, invitation/password
  setup, reset, token, rate-limit, and audit services. Website adapters keep
  disabled public registration/resend behavior, legacy email verification,
  member/admin privilege rules, ownership, and the restored UI. The package
  helper module's stable consumer API is undocumented; that upgrade caveat
  and the version-matched docs commands are in the project guide. Installed
  package files were not edited. Its `guided_docs/CONFIGURATION.md` still
  calls published 1.1.0 a “release candidate” in the database-driver
  paragraph; the exact location and clarification are in the project guide.
- MySQL is the primary database. One standard Django migration package per
  app is active: `users/migrations/` and `website/migrations/`. Both engines
  use the same current models and `abouts_*` domain table mappings. Do not
  run this clean migration history against older populated databases; use
  the separate compatibility review first.

## Roles and demo walkthrough

The application has member and user account labels; a Founder is a
`TeamProfile` display category and grants no extra privilege. Django staff
flags and model permissions control admin access. The guarded demo commands
create a member, a Founder-category member, and a limited staff content admin
on a new, explicitly confirmed local `demo_` database. No password or email
is included in the seed. See [demo-data.md](demo-data.md) for exact MySQL and
SQLite commands, login URLs, local password setup, permissions, and safe
removal.

## Verification

- In-memory SQLite website suite after the demo guard fix: **84 tests run,
  83 passed, 1 skipped, 0 failed**. The skip is the MySQL-specific fresh-schema test. This run also
  covers `.env` discovery and process precedence, strict boolean parsing,
  development and production origins, WSGI/ASGI startup from outside the
  checkout, redirect/config synchronization, static discovery, and auth-log
  token redaction. Demo tests cover repeated seeding, password preservation,
  member/founder login, limited admin permissions, production and
  nonlocal-target refusal, safe removal, acceptance of Django's active test
  database, and rejection of test-like names or mismatched connections.
- `manage.py check`: passed with no issues.
  `makemigrations --check --dry-run --noinput`: no changes detected.
  `pip check`: no broken requirements among installed distributions.
  `collectstatic --noinput`: passed, 0 copied and 175 unchanged. The
  requirements-lock dry run could not reach the package index; `django-redis`
  and `redis` are absent from this virtualenv, so production-extra installation
  and a full lock resolution remain pending. Installed package version:
  DID-DJCore 1.1.0.
- Synthetic production configuration: `check --deploy --tag security` passed
  with 3 warnings (private media policy review, HSTS subdomains, HSTS preload).
  The full production check remains pending: production mode rejects SQLite,
  while a fake MySQL `.invalid` host returned `(2005, Unknown server host
  'mysql.example.invalid' (11001))` during Django's backend-specific model
  checks. No real database, Redis service, or SMTP endpoint was contacted.
- The agent forced `django.db.backends.sqlite3` with `:memory:` and did not
  connect to or modify MySQL. Its TCP probe to `127.0.0.1:3306` timed out. The
  current local settings resolve to MySQL at `localhost`, base schema
  `did_db`, and `TEST.NAME=test_did_db`; credentials were not printed.
- The owner’s corrected local MySQL run created and destroyed the separate
  `test_did_db` database. Fresh migrations, including DID-DJCore 0003, and
  the MySQL fresh-schema test passed. The full website suite reported **84
  passed, 0 skipped, 0 failed**; demo safety, seed, removal, login, and
  permission tests passed. This owner-run result is not an existing-data
  upgrade rehearsal and was not independently rerun by this agent. The owner
  ran it after the current demo guard fix.
- The preceding owner run had **82 tests: 73 passed, 9 errored** because the
  old `demo_`-only guard rejected Django's active `test_did_db` schema. The
  guard fix now requires the original base schema, generated `TEST.NAME`,
  Django-mutated settings, and live connection to agree on Django's exact
  disposable test database, in addition to loopback, development mode,
  `DEBUG=True`, and exact confirmation. Normal command use still requires a
  local `demo_` database; a `test_` name or environment flag alone is not
  accepted. The owner's passing run verifies this path on MySQL.
- An existing-data MySQL upgrade rehearsal remains unverified. The test run
  used a fresh schema and did not modify the working database.
- DID-DJCore's Redis-enabled package suite previously passed **83 passed, 4
  skipped** (reported package result; not rerun in this handoff). GitHub
  Actions run [49116335183](https://github.com/Dedicated-IT-Developers/did_djcore/actions/runs/49116335183)
  independently shows successful PostgreSQL 16.16 and MariaDB 11.8.10 jobs;
  each completed the consumer upgrade and invitation-concurrency test step.
  Package MySQL invitation concurrency remains unverified.
- SMTP delivery and live Redis service behavior were not tested. Browser-based
  desktop/mobile, keyboard, and interactive-flow review remains unverified
  because this agent environment could not connect to the local runserver.
  Django test-client route tests cover the main public pages and custom 404.
  Production deployment, provider TLS/proxy/storage behavior, and the full
  production `check --deploy` remain unverified. The original
  `static/images/about-did.png` has not been recovered; supply the original
  team/about photo to restore that image exactly.

## Git and repository handoff

The local Git repository currently has no commits or configured remote. The
reviewed public baseline was revalidated after the demo guard and handoff
updates: it still contains exactly 134 present files, including
`config/settings.py`, `website/demo_data.py`, `website/test_demo_commands.py`,
and the current development/handoff docs. The reviewed baseline is listed in
[`git-initial-baseline-allowlist.txt`](git-initial-baseline-allowlist.txt);
private settings, databases, uploads, backups, dependency environments,
generated static output, and internal recovery notes are excluded. Internal
legacy planning and cleanup notes remain in the local working tree and were
not deleted. The current allowlist has 134 existing files; 10 other
non-ignored files remain unlisted: `docs/cleanup-proposal.md`,
`docs/legacy-data-migration-plan.md`, `docs/legacy-feature-inventory.md`,
`docs/static-conflicts.md`, four archived plans under
`docs/superpowers/plans/`, and the two unreferenced files under
`static/django_select2/`. They are excluded because they are internal history
or their asset provenance/license is unverified; review them separately
before deciding to publish or remove them.

No custom dashboard template or admin dashboard asset is in the 134-file
allowlist. The only `dashboard.css` copies found are under generated
`staticfiles/` output and local recovery/backup trees; those paths are
excluded. The active Django admin assets come from installed Django 6.1.4,
whose distribution declares BSD-3-Clause. The older copied admin CSS has no
separate source/template attribution or license record in this checkout, so
its redistribution status remains unverified; do not add it to the public
baseline without confirming its provenance. The unreferenced
`static/django_select2/` files are also excluded, with source and license
unverified as recorded in [ui-build.md](ui-build.md).

The intended destination is
[`Dedicated-IT-Developers/did-official-website-v2`](https://github.com/Dedicated-IT-Developers/did-official-website-v2).
It was rechecked for this handoff: visibility is public, repository size is
zero, default branch is `main`, and the GitHub contents endpoint reports that
the repository is empty. The local workspace still has no remote or commits.
The agent sandbox grants read access but not write access to `.git`; do not
attempt a commit here. Use these steps from a writable local checkout. They
require the GitHub CLI
(`gh`) to be authenticated through its normal login flow. The commands below
are separated so you can inspect the staged file list and full staged diff
before committing.

```powershell
$ErrorActionPreference = 'Stop'
Set-Location C:\devs\did-official-v2
$mainBranch = @(git branch --list main)
if ($mainBranch.Count -gt 0) { throw 'Local main already exists; inspect branches before continuing.' }
git branch -M main
if ($LASTEXITCODE -ne 0) { throw 'Could not rename the local branch to main.' }

$paths = @(Get-Content docs/git-initial-baseline-allowlist.txt | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$expectedCount = 134
if ($paths.Count -ne $expectedCount) { throw "The reviewed allowlist must contain exactly $expectedCount paths." }
if (@($paths | Sort-Object -Unique).Count -ne $expectedCount) { throw 'The allowlist contains duplicate paths.' }
# In a single-quoted .NET regex, \. matches the literal dot in `.venv`.
$unsafe = @($paths | Where-Object { ($_ -match '(^|/)\.env($|\.)' -and $_ -notin @('.env.example', '.env.production.example')) -or $_ -match '(^|/)(media|backups?|\.venv|venv|node_modules|__pycache__)(/|$)' -or $_ -match '\.(sqlite3?|db|sql|dump)$' })
if ($unsafe.Count -gt 0) { throw "The allowlist contains a private or generated path: $($unsafe -join ', ')" }
$missing = @($paths | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
if ($missing.Count -gt 0) { throw "Allowlisted files are missing: $($missing -join ', ')" }
git add -- $paths
if ($LASTEXITCODE -ne 0) { throw 'Git could not stage the reviewed allowlist.' }
$expected = @($paths | Sort-Object)
$staged = @(git diff --cached --name-only | Sort-Object)
if (Compare-Object $expected $staged) { throw 'Staged paths do not exactly match the reviewed allowlist.' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'The staged patch has whitespace errors.' }
git diff --cached --name-only
git diff --cached --stat
git diff --cached
git status --short
```

Review the staged names and diff. Continue only if the names match the
allowlist and the patch contains no private data or unexpected changes. This
commit block repeats the path and whitespace guards immediately before the
commit:

```powershell
$paths = @(Get-Content docs/git-initial-baseline-allowlist.txt | ForEach-Object { $_.Trim() } | Where-Object { $_ } | Sort-Object)
$staged = @(git diff --cached --name-only | Sort-Object)
if ($paths.Count -ne 134 -or (Compare-Object $paths $staged)) { throw 'Staged paths changed after review; do not commit.' }
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'The staged patch has whitespace errors.' }
git commit -m 'Establish DiD website v2 baseline'
if ($LASTEXITCODE -ne 0) { throw 'The initial commit failed; inspect Git status before retrying.' }
```

Add the verified destination as `origin` only after the local commit:

```powershell
$repo = 'Dedicated-IT-Developers/did-official-website-v2'
$remote = 'https://github.com/Dedicated-IT-Developers/did-official-website-v2.git'
if ((git remote) -contains 'origin') { throw 'origin already exists; inspect it before continuing.' }
git remote add origin $remote
if ($LASTEXITCODE -ne 0) { throw 'Could not add the intended origin remote.' }
```

Verify public visibility, repository size, default branch, and that there are
no remote refs immediately before the first push:

```powershell
$ErrorActionPreference = 'Stop'
$repo = 'Dedicated-IT-Developers/did-official-website-v2'
$remote = 'https://github.com/Dedicated-IT-Developers/did-official-website-v2.git'
$repoState = gh api "repos/$repo" --jq '[.visibility, (.size|tostring), .default_branch] | @tsv'
$repoStateExit = $LASTEXITCODE
$actualRemote = git remote get-url origin
$remoteExit = $LASTEXITCODE
$branch = git branch --show-current
$localHead = git rev-parse --verify main
$headExit = $LASTEXITCODE
$remoteRefs = git ls-remote origin
$remoteRefsExit = $LASTEXITCODE
if ($repoStateExit -ne 0 -or $repoState.Trim() -ne "public`t0`tmain" -or
    $remoteExit -ne 0 -or $actualRemote.Trim() -ne $remote -or
    $branch -ne 'main' -or $headExit -ne 0 -or $remoteRefsExit -ne 0 -or $remoteRefs) {
    throw 'The GitHub destination changed or is not empty; keep the local commit and do not push.'
}
git push -u origin main
if ($LASTEXITCODE -ne 0) { throw 'The non-force push failed; inspect the local and remote state.' }
```

After a successful push, verify the new branch and repository file list:

```powershell
git ls-remote --heads origin main
if ($LASTEXITCODE -ne 0) { throw 'Could not read the pushed branch.' }
gh api "repos/$repo/contents" --jq '.[].path'
```

## Remaining work

1. Run the allowlisted baseline and push from a local environment where Git
   metadata is writable; verify the commit and remote branch afterward.
2. Rehearse any upgrade of older existing data separately; the reported
   MySQL run exercised fresh migrations only.
3. Supply the original About/team photo, then review desktop/mobile layouts,
   keyboard navigation, and live invitation flow in a browser that can reach
   the local server.
4. Verify SMTP, Redis, proxy/TLS, storage permissions, and deployment checks
   in staging. Do not treat local tests as production validation.
