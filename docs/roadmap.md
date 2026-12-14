# Roadmap

This roadmap distinguishes the implemented website from proposals. Nothing in
the proposed-feature sections is implemented or available to users today.
The [feature inventory](feature-inventory.md) documents the current code.

## Implemented today

- Public Home, About, Projects, Project details, Team, Portfolio, and Join
  pages, including project filtering/sorting, active-only sliders, public
  content filters, empty states, canonical project links, and a custom 404.
- DID-DJCore session login, POST/CSRF logout, password recovery, and
  administrator-created activation/password setup. Public registration and
  activation resend are disabled by default.
- Member-owned editing for an already linked profile and its existing
  personal projects. Django admin manages website content and restricted
  member accounts; there is no custom staff dashboard.
- A guarded fictional demo dataset for a member, a Founder-category profile,
  and a limited staff content administrator.
- Standard Django migration histories shared by SQLite and MySQL, with the
  current website models mapped to the existing `abouts_*` tables.

## Current constraints

- `CustomUser.role` is only `user` or `member`. Founder, Co-founder,
  External expert, Member, and Alumni are `TeamProfile` display categories,
  not separate account permissions.
- Members cannot create a profile or a new personal project through the
  current site. Administrators link profiles and control publication.
- Join applications, newsletter submissions, résumé downloads, and policy
  pages are marked unavailable; do not present them as working forms.
- Public profiles can show `public_email`, phone, address, website, and social
  links; Join can show the configured organization contacts. Review consent
  before publication.
- Existing populated SQLite/MySQL databases have different migration
  histories and need a separate compatibility rehearsal.
- Current verification and deployment limits are recorded in the
  [development handoff](development-handoff.md), not repeated as a project
  chronology here.

## Proposed features

### 1. Member wins

- **Intended users:** Members, with reviewers drawn from staff/admins; the
  public may see only entries approved for publication.
- **Practical MVP:** A signed-in member submits a short achievement or
  milestone with a title, description, date, optional evidence link, and
  requested visibility. New entries are private/pending until reviewed.
- **Later enhancements:** Categories, evidence attachments, edit history,
  comments from reviewers, portfolio integration, and searchable timelines.
- **Dependencies:** A new achievement model, ownership checks, a moderation
  queue, notification policy, and agreed visibility states.
- **Security, privacy, accessibility:** Escape submitted content; validate
  links and any uploads; enforce owner/reviewer permissions; collect only
  needed personal data; provide keyboard-accessible forms, status text, and
  meaningful link labels.
- **Open decisions:** Which account labels can submit; whether wins can be
  private, member-only, or public; what evidence is required; who verifies
  claims; retention and appeal rules.
- **Suggested phase:** Phase 1, after moderation and visibility policy is
  approved.

### 2. Badges and recognition

- **Intended users:** Members receiving recognition and admins/reviewers
  responsible for issuing and verifying it.
- **Practical MVP:** Admin-issued badges with a named criterion, issuer,
  issue date, optional evidence/reference, recipient, and revocation state.
  Gold, silver, and bronze are examples only; no tier system exists today.
- **Later enhancements:** Verified evidence, automatic awards from defined
  activity, expiration, public badge pages, and downloadable credentials.
- **Dependencies:** Agreed criteria and issuer authority; a badge model,
  audit history, and recipient display/consent rules. Member wins or course
  completion could become evidence sources later.
- **Security, privacy, accessibility:** Restrict issuing/revoking to
  authorized staff; prevent recipients from self-awarding; log decisions;
  avoid exposing evidence or personal details; give each badge a text label
  and accessible explanation.
- **Open decisions:** Whether tiers are wanted; who may issue or revoke;
  evidence standards; whether badges are public by default; how a revoked
  credential appears to viewers.
- **Suggested phase:** Phase 2, after criteria and the member-wins evidence
  process are established.

### 3. Community forum

- **Intended users:** Eligible members, founders, alumni, and invited experts.
  Founder and Alumni are profile labels today and do not grant forum access.
- **Practical MVP:** Authenticated discussion categories, threads, replies,
  member reporting, and moderator hide/restore actions. Begin with a small,
  explicitly approved audience and no private messages.
- **Later enhancements:** Topic subscriptions, search, events, expert Q&A,
  and carefully scoped private groups.
- **Dependencies:** An account-eligibility policy for each audience; invited
  expert onboarding; forum/thread models; moderation staffing, reporting, and
  retention processes.
- **Security, privacy, accessibility:** Apply per-category authorization on
  every read/write; escape user content; add spam throttles and abuse
  reporting; protect private discussions from indexing; make moderation
  actions auditable; support keyboard navigation and reduced motion.
- **Open decisions:** Who can join; whether experts receive member accounts;
  public versus private categories; moderator response targets; reporting,
  blocking, retention, and export rules.
- **Suggested phase:** Phase 3, after access groups and moderation operations
  have been tested.

### 4. Blog

- **Intended users:** Staff authors, editors, and public readers.
- **Practical MVP:** Admin-managed articles with draft, review, approved, and
  published states; author attribution; publication date; and an accessible
  public article page. Use existing Django admin permissions until separate
  editorial roles are explicitly designed.
- **Later enhancements:** Categories, tags, scheduled publication, image
  captions, RSS, and revision comparison.
- **Dependencies:** Editorial ownership and approval policy, article model,
  sanitization rules for rich text, and local image handling.
- **Security, privacy, accessibility:** Limit who can publish; sanitize any
  rich text; validate image uploads and alt text; use semantic headings,
  visible dates, and readable focus states.
- **Open decisions:** Who may author/edit/approve; whether comments are
  allowed; rights and attribution for images; corrections and archive policy.
- **Suggested phase:** Phase 2, alongside the first reviewed content workflow.

### 5. Featuring with moderation

- **Intended users:** Members or editors submitting eligible work, and
  authorized reviewers deciding what is featured.
- **Practical MVP:** A submission queue for a defined content type with
  `draft`, `pending`, `approved`, `rejected`, and `published` states,
  reviewer notes, transition timestamps, and a clear public display rule.
- **Later enhancements:** Featuring for member wins, projects, blog posts,
  campaigns, time-limited homepage placement, and scheduling.
- **Dependencies:** A chosen source content type, moderation permissions,
  audit trail, notification policy, and an agreed link to public visibility.
- **Security, privacy, accessibility:** A private draft must never leak from
  public querysets; state changes must be permission-checked POST actions;
  prevent duplicate submissions; offer clear rejection/appeal text and
  accessible review controls.
- **Open decisions:** Which submissions qualify; whether approval also makes
  content public; who can approve/reject; expiration, appeal, and conflict
  review rules.
- **Suggested phase:** Phase 1, as shared moderation groundwork for member
  wins and later editorial features.

### 6. Self-paced short courses and microcredentials

- **Intended users:** Members and learners; course authors and authorized
  assessors/admins.
- **Practical MVP:** One short course with accessible lessons, a defined
  assessment, saved progress, completion criteria, and an admin-reviewed
  completion record. Do not issue a certificate until its meaning and
  verification process are approved.
- **Later enhancements:** Multiple courses, reusable question banks,
  retakes, progress dashboards, certificates, badges, and public credential
  verification.
- **Dependencies:** Course/lesson/assessment models; content-authoring
  permissions; completion and identity policy; storage and accessibility
  review.
- **Security, privacy, accessibility:** Protect learner records; enforce
  attempt limits server-side; design for keyboard/screen-reader use and
  low-bandwidth access; do not promise anti-cheating guarantees without a
  separately evaluated assessment model.
- **Open decisions:** Credential requirements, assessment pass rules,
  identity assurance, retakes, expiration, issuing authority, verification,
  revocation, and appeal process.
- **Suggested phase:** Phase 4, after learner outcomes and credential policy
  are approved.

### 7. Dedicated member dashboard

- **Intended users:** Signed-in members with an existing linked `TeamProfile`.
- **What exists:** `/member/profile/` edits the member's own linked profile;
  `/member/projects/<id>/edit/` edits an existing personal project only when
  it belongs to that member's profile. The member portfolio displays public
  profile/project data. Members cannot create profiles or new projects.
- **Practical MVP:** A single member landing page that links to those existing
  editors and shows the member's profile/publication state, owned projects,
  contributions, and account recovery guidance. Keep each action
  owner-scoped; do not duplicate the forms or authorize editing by submitted
  IDs alone.
- **Later enhancements:** Profile-completeness guidance, pending review
  states, wins/badges/course progress, and accessibility preferences.
- **Dependencies:** Confirmed member navigation and ownership checks; linked
  profile behavior; moderation status from future features.
- **Security, privacy, accessibility:** Require authentication; show only
  the signed-in member's private data; recheck ownership on every action;
  provide clear headings, keyboard access, and status announcements.
- **Open decisions:** Which account-only information belongs on the page;
  whether members may eventually create projects/profiles; how publication
  approval is shown; whether the dashboard is a separate route or an improved
  member home page.
- **Suggested phase:** Phase 1, as a navigation layer over the existing
  owner-scoped features.
