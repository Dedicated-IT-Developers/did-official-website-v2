# Administrator manual

## Sign in and permissions

Open `/admin/` and sign in with an active staff or superuser account that has
the required Django model permissions. A non-superuser account manager needs
the user add and change permissions to create member accounts. Staff status
alone does not grant every model permission.

Non-superuser account managers cannot view or edit staff/superuser records,
change passwords through the admin action, or grant staff/superuser flags.
Only a superuser can manage those Django privilege fields. The application
role (`user`/`member`) is not an admin privilege.

## Create and invite a member

1. Open Users → Custom users → Add.
2. Enter a valid unique email, username, names, and the allowed application
   role (`user` or `member`).
3. Save. The account starts inactive, without staff/superuser privileges,
   and without a usable password. DID-DJCore records a pending password-setup
   invitation and sends a link through the configured email backend.
4. Tell the member to follow the invitation before its 24-hour default
   lifetime expires, set a password, and activate the account on that page.

Local development uses console email; automated tests use in-memory email.
Production SMTP delivery requires configured secrets and provider testing.

To reissue a lost or expired pending invitation, select the inactive pending
account and run **Reissue activation invitation**. This admin action does not
depend on public resend being enabled and does not activate or promote the
account. Pending activation-only invitations created before DID-DJCore 1.1.0
retain the separate activation and password-reset sequence.

## Manage profiles and projects

The admin lists the ten current website models: Education, Experience,
OrganizationContact, PersonalProject, Project, ProjectContributor,
ProjectImage, ProjectRole, SliderPoster, and TeamProfile.

- Create or link a TeamProfile to the correct account only after verifying
  identity. A new user account does not automatically create or publish a
  profile.
- Review `is_public` on profiles and projects before publishing. New profiles
  and projects default to private.
- Only active slider posters appear in the Home slider.
- Public portfolios display the profile's public email, phone, address,
  website, and social links when populated. The Join page displays configured
  organization contact email, phone, address, and website. Check consent and
  accuracy before setting those values or publishing the associated profile.
- The member interface can edit only an existing profile and personal
  projects owned by the signed-in member. It does not add new profiles or
  projects.

There is no separate custom admin dashboard. Use Django admin for the
implemented staff workflows.

For a local walkthrough, the development-only dataset includes `demo-admin`,
a staff content administrator with website-model permissions only. It is not
a superuser and cannot manage user accounts. Create its password locally as
documented in [demo-data.md](../demo-data.md); no password is included here.

## Existing active accounts with unverified email

Review such accounts individually. Independently verify the person's control
of the email address, record the approval in the organization's authorized
administrative record, and have a superuser set only `is_email_verified=True`
for the specific active account. Do not change password, active/staff/
superuser flags, role, groups, permissions, or profile links as part of this
verification. A guarded shell example is in
[`auth-and-account-workflow.md`](../auth-and-account-workflow.md). Public
registration and resend can remain disabled throughout.

