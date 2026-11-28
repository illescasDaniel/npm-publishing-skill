---
name: npm-publishing
description: Publish a JavaScript or TypeScript package to npm with a preflight check, README verification, scoped-name fallback, and browser-based 2FA approval. Use when asked to publish or release a package to npm, prepare a project for npm, pick an npm package name, bump a version and publish, or fix an npm page with a missing README.
---

# npm publishing

Publishing is one-way: an npm version is public and cannot be edited or reused. Do the preflight, get explicit approval
for the exact version, commit and push the release, then publish once.

## 1. Pick a name that will pass

Check the name is free before anything depends on it:

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://registry.npmjs.org/<name>   # 404 = free, 200 = taken
```

A free name can still be rejected at publish time with `E403 Package name too similar to existing packages`. Do not
keep guessing names. Switch to a scoped package `@<npm-user>/<name>` (get the user from `npm whoami`), add
`"publishConfig": {"access": "public"}` to `package.json`, and publish that. Scoped packages default to private, so
`access: public` is required for a public release.

Prefer a name that says what the project does; avoid vendor trademarks.

## 2. Prepare the package

- `package.json`: `name`, `version`, `description`, `license`, `repository`, `engines`, and `files`.
- `bin` values must be plain paths (`bin/cli.js`). npm 12 removes a leading `./` and then drops the bin entry, so
  verify the mapping in the packed tarball.
- `README.md` at the repository root. npm takes the README from the published tarball, and a published version cannot
  be edited. Use absolute image URLs (`raw.githubusercontent.com` or a CDN); relative paths break on the npm page.
- `LICENSE`, `.gitignore`, and a `description` that reads well on the package page.
- `npm pack --dry-run` must list `README.md`, `LICENSE`, and every runtime file. The `files` field controls the rest.

## 3. Verify before publishing

```bash
npm ci
npm test
npm run typecheck   # when present
npm pack --dry-run
```

Test the packed tarball away from the checkout:

```bash
npx --yes --package ./<name>-<version>.tgz <bin> --help
```

Confirm the version is new (`npm view <name>@<version> version` returns 404) and get the user's go-ahead for that
exact version.

## 4. Commit and push the release

After the user approves the exact version, apply the version bump and finish the release checks on that version.
Commit the intended release changes, including package metadata and lockfiles, then push the commit to the intended
remote branch. Do not include unrelated changes. Confirm the pushed commit contains the exact files and version to
publish; if the commit or push cannot be completed, stop before publishing and explain the blocker. Do not publish
from a working tree with uncommitted package changes, or when the release commit has not reached the remote.

## 5. Publish with 2FA

- `npm whoami` must succeed. If it does not, the user runs `npm login` themselves; never ask for a password or token.
- Run `npm publish` in an interactive terminal. With `auth-type=web`, npm prints an
  `https://www.npmjs.com/auth/cli/...` link and waits for the user to approve in the browser.
- If the agent has no TTY, npm redacts the link. Run the publish under a pseudo-terminal with
  `scripts/publish-with-2fa.py`, which presses Enter at the prompt and shows the link:

```bash
python3 scripts/publish-with-2fa.py --cwd . -- npm publish
```

- Wait for the user to approve. Success prints `+ <name>@<version>`.

## 6. Verify the release

```bash
npm view <name> version
curl -s https://registry.npmjs.org/<url-encoded-name> \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(bool(d.get('readme')), d.get('readmeFilename'))"
npx --yes <name>@<version> --help   # in a clean directory
```

- Registry propagation can take a few minutes. A `404` right after publishing is normal.
- While processing, the npm page can show a placeholder version (for example `0.0.0-stage`) with no README. If the
  registry `readme` is present, hard-refresh the page. If it is missing, bump a patch version and publish again; never
  reuse the old version.
- After the first publish, set the package's publishing access to require 2FA and disallow tokens in the npm settings.

## Rules

- Never publish, bump, tag or push without explicit approval for that exact version. Commit and push the release before publishing.
- Never put tokens, one-time codes, passwords or `.npmrc` contents in chat, logs or the repository.
- Never reuse a published version. Deprecate or yank it and release a patch.
- Do not ship secrets, private paths or files that are not meant to be public; check `npm pack --dry-run` first.
