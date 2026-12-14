# Restored UI build notes

## Current inputs

- Public templates: `templates/base.html`, `templates/home.html`,
  `templates/about.html`, `templates/projects.html`,
  `templates/view_projects.html`, `templates/team.html`,
  `templates/portfolio.html`, `templates/how_to_join.html`, and
  `templates/partials/`.
- Tailwind input: `static/css/tailwind-input.css`.
- Tailwind output served by Django: `static/css/tailwind-built.css`.
- Tailwind config: `tailwind.config.js`; package manifest/lock: `package.json`,
  `package-lock.json`.
- Scanner globs: `./templates/**/*.html`, `./static/**/*.js`, and
  `./**/forms.py`. Python view/model strings are not scanned automatically;
  dynamic class names must be literal in scanned templates/JS or added to a
  future explicit safelist.
- Tailwind 3.4 configuration uses class-based dark mode, CSS variable color
  extensions (`primary`, `background`, `text`, `border`), and no plugins.
- Font Awesome 6.0.0 CSS and font files are local at
  `static/vendor/fontawesome/`, with the upstream `LICENSE.txt` alongside
  them. The notice covers the relevant code, icon, and font license terms.
  These vendored files are the exact package assets used by templates; the
  separate npm package is not needed for the Tailwind build. Tailwind CSS
  3.4.19 is an MIT-licensed build dependency recorded in `package-lock.json`;
  only generated CSS and the build tool dependency are included, not its
  installed package files. No remote font/CDN is used.
- Local brand files are `static/did-logo.png` and `static/logo.png`. The
  favicon, shirt art, fallback portraits, project images, and profile uploads
  are in `media/` and served from `MEDIA_ROOT` in development. Do not move
  uploaded media into collected static files.

## PowerShell commands

Install exactly from the committed lockfile:

```powershell
npm ci
```

Build the CSS:

```powershell
npx tailwindcss -c .\tailwind.config.js -i .\static\css\tailwind-input.css -o .\static\css\tailwind-built.css --minify
```

Watch while editing:

```powershell
npx tailwindcss -c .\tailwind.config.js -i .\static\css\tailwind-input.css -o .\static\css\tailwind-built.css --watch
```

Then collect files for deployments that serve `STATIC_ROOT`:

```powershell
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
```

`collectstatic` is not required for Django's local development static file
server. The project settings search the source `static/` tree and installed
package/admin assets; collectstatic writes deployment output to `staticfiles/`.
The project static files take precedence in source lookup. The old copied
`static/admin/` tree that shadowed Django admin assets is not part of the
current source static tree. Treat any existing `staticfiles/` output as
generated local data; it is excluded from the source baseline. Review
`collectstatic` output after changing filenames.

The unreferenced `static/django_select2/` files are retained in the local
working tree but excluded from the public baseline: the project has no
`django-select2` dependency or template/config reference for them, and their
upstream license/source was not established. Do not re-add them without
verifying provenance and license.

## Editing rules

Keep CSS/JS local and preserve the active DID-DJCore CSP. Do not add inline
style blocks, inline event handlers, `unsafe-inline`, or remote CDNs. After
changing Tailwind classes, rebuild `tailwind-built.css`; after changing source
assets for a deployment, run `collectstatic --noinput`. The generated CSS is a
served source asset and should be committed with its matching source/config so
deploys do not depend on a Node build step. Commit `package-lock.json`; use
`npm ci` for reproducible installs. Do not commit `node_modules/` or generated
`staticfiles/`.

CSS loads in `base.html` as `vendor/fontawesome/css/all.min.css`,
`css/tailwind-built.css`, `css/customcss.css`, and shared page CSS, followed by
each public page's own CSS through `headaddons`. Keep the load order: Tailwind
provides utilities, `customcss.css` contains shared alignment/auth fixes, and
page CSS preserves the original visual details.
