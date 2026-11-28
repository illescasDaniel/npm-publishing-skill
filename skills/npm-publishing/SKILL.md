---
name: npm-publishing
description: Publish a JavaScript or TypeScript package to npm with a preflight check, README verification, scoped-name fallback, and browser-based 2FA approval. Use when asked to publish or release a package to npm, prepare a project for npm, pick an npm package name, bump a version and publish, or fix an npm page with a missing README.
metadata:
  version: "1.0.2"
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

Approval to publish the exact version covers preparing, committing and pushing its release commit to the intended
remote branch. After approval, apply the version bump and run the checks on that version. Commit the intended release
files, including the package metadata and lockfiles.

Before running `npm publish`, push that commit and query the remote directly. Set `release_remote` and `release_branch`
to the repository's intended destination, such as `origin` and `main`.

```bash
release_commit=$(git rev-parse HEAD)
git push "$release_remote" "$release_commit:refs/heads/$release_branch" &&
  remote_commit=$(git ls-remote --exit-code "$release_remote" "refs/heads/$release_branch" | cut -f1) &&
  test "$remote_commit" = "$release_commit"
```

Publish only the package built from the verified commit. If the push fails, the remote SHA differs, or the package
has uncommitted changes, resolve the discrepancy before publishing. After publication, report both the npm version
and the verified remote commit.

## 5. Publish with 2FA

- `npm whoami` must succeed. If it does not, the user runs `npm login` themselves; never ask for a password or token.
- Run `npm publish --auth-type=web --no-browser` in a PTY. npm may still print a browser-launch prompt.
  Share the `https://www.npmjs.com/auth/cli/...` link from the running command once and leave stdin alone.
  npm polls for approval while the user opens the link. Sending Enter can invoke a missing browser launcher and
  end the publish even though the user can open the same link manually.
- If your shell cannot allocate a PTY, use the helper in this skill directory. It streams the link and waits
  without sending keyboard input.

```bash
python3 <skill-dir>/scripts/publish-with-2fa.py --cwd /path/to/package -- npm publish --auth-type=web --no-browser
```

- Keep the original publish running while approval is pending. Success prints `+ <name>@<version>`.
  If it exits with an error, check the exact version in the registry before retrying. Share a fresh
  approval link only when the previous process has exited and the approved version is still unpublished.

## 6. Verify the release

```bash
npm view <name> version
curl -s https://registry.npmjs.org/<url-encoded-name> \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(bool(d.get('readme')), d.get('readmeFilename'))"
npx --yes <name>@<version> --help   # in a clean directory
```

- After npm accepts the publish, allow a few minutes for the exact version, README and tarball to propagate.
  Use `npm view <name>@<version> version --prefer-online` and retry registry checks after a short pause.
  A version or tarball `404` during propagation calls for another verification check.
- Once the exact version and tarball resolve, confirm the README. If the published tarball omitted it,
  fix the packaging and get approval for a new patch version.
- After the first publish, set the package's publishing access to require 2FA and disallow tokens in the npm settings.

## Rules

- Never publish, bump, tag or push without explicit approval for that exact version. Commit and push the release before publishing.
- Never put tokens, one-time codes, passwords or `.npmrc` contents in chat, logs or the repository.
- Never reuse a published version. Deprecate or yank it and release a patch.
- Do not ship secrets, private paths or files that are not meant to be public; check `npm pack --dry-run` first.
