# Member manual

## Sign in

Use `/auth/login/` with the email address and password on the account. Public
registration and public resend are normally disabled. If an administrator
created the account, follow the invitation, set a password, and activate the
account on that page. Password recovery is at `/auth/password-reset/`.

## Available pages and tasks

- Browse public projects at `/projects/`; use category/status filters and the
  sort control. Open a public project at `/projects/<id>/`.
- Browse the team at `/team/` and a public portfolio at
  `/portfolio/<username>/`.
- Edit your linked profile at `/member/profile/`. The form edits display
  name, position, bio, skills, website, GitHub, LinkedIn, Instagram, and the
  separate public email field.
- Edit an existing personal project that belongs to your profile. The form
  edits its name, description, link, technologies, features, and public
  visibility.

Member editing is limited to the signed-in account's own profile and owned
projects. The profile form does not create a profile, upload a photo, or
change its public/private status. Members cannot create new personal projects
through the current site. Ask an administrator to link a missing profile or
change profile publication status.

## Public visibility

When an administrator publishes your profile, the portfolio can display your
profile details and any populated `public_email`, phone, address, website,
and configured social links. Public personal projects and public team project
contributions appear there. Review contact information with the administrator
before profile publication; the account login email is a separate field.

## Common problems

- **Invitation expired or already used:** contact an administrator for a
  new invitation if the account is still awaiting activation.
- **You have an older activation-only invitation:** follow the activation
  link, then use the password-reset page to set your first password.
- **Profile editor shows that no profile is linked:** an administrator must
  connect the account to a `TeamProfile`.
- **A portfolio or project returns 404:** it may be unpublished, missing, or
  not owned by the signed-in account. Contact an administrator if you believe
  it should be visible.
- **A project does not appear publicly:** the project or personal project
  may be marked private.

