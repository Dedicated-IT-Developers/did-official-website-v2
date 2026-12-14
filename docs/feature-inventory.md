# Implemented feature inventory

This page describes the current code paths. Proposed work is listed in the
[roadmap](roadmap.md), not as an existing feature.

## Public site

| Page or behavior | Current implementation |
| --- | --- |
| Home | Renders active slider posters and up to three public projects and four public team profiles. The missing original team photo is shown as an accessible, local placeholder in the same frame. |
| About | Restored public About page using local static assets. |
| Projects | Lists public projects with category and status query filters, newest/oldest/name sorting, pagination, and empty results. |
| Project details | Shows public project records at `/projects/<id>/`; the old `/view_projects/<id>/` path redirects to the canonical route. |
| Team | Lists only public profiles, grouped by team role, with an empty state. |
| Portfolio | Resolves a public profile by username; shows public personal projects and public DiD project contributions. |
| Join | Shows configured organization contact information and a clear empty state when none is configured. Unsupported application and newsletter submissions are disabled and labeled unavailable. |
| Missing pages | Uses the project's 404 handler. |

The preserved templates load local CSS, JavaScript, fonts, and icon assets.
They do not require a remote CDN. The public website test suite checks the
main routes, active-only sliders, filters/sorting, contributor links, empty
states, unavailable forms, and local asset use.

## Authentication and member access

- The published DID-DJCore 1.1.0 release provides session login, logout, registration, activation,
  invitation-based initial password setup, and password-reset services and
  routes.
- Public registration and public activation resend are independently gated
  and disabled by default.
- Logout is POST-only and protected by CSRF.
- An authorized administrator can create an inactive, unprivileged account;
  the package sends a time-limited, single-use invitation to set a password
  and activate the account. The website marks its legacy email-verification
  field after successful completion.
- A guarded local demo command creates fictional member, Founder-category
  profile, and limited staff content-admin identities without passwords or
  email. Founder is a profile category, not an account permission. See
  [demo-data.md](demo-data.md) for setup and safe removal.
- A signed-in member can edit their own linked profile and existing personal
  projects through owner-scoped views. There is no member workflow to create
  a profile or add a new personal project.
- Accounts without a linked profile receive a safe missing-profile page.

## Admin and permissions

Django admin manages the ten current website models, user accounts, and
content. Non-superuser account managers need the relevant user permissions;
they cannot inspect or alter staff/superuser accounts or grant themselves
staff or superuser flags through the member account form. Public profile,
project, and slider visibility is controlled by the explicit model fields.

There is no custom admin dashboard. The Django admin is the only implemented
staff management interface.

## Public data visibility

Only profiles with `TeamProfile.is_public=True` appear in the team directory
and portfolio routes. Public profiles display their `public_email`, phone,
address, website, and configured social links when those fields are set.
Organization contact email, phone, address, and website are displayed on the
Join page when present. These are intentionally public fields; review their
values before publishing a profile or contact record. The account login email
is not used as a substitute for `public_email`.


**Missing original asset:** supply the DiD team/about photo at `static/images/about-did.png`; no unrelated image is used as a substitute.
