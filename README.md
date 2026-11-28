<p align="center"><img src="assets/icon.svg" alt="npm-publishing icon" width="96"></p>

# npm-publishing

[![tests](https://github.com/illescasDaniel/npm-publishing-skill/actions/workflows/test.yml/badge.svg)](https://github.com/illescasDaniel/npm-publishing-skill/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Publish a JavaScript or TypeScript package to npm without the usual surprises. The skill checks the name before you
build around it, verifies that the README actually ships, tests the packed tarball, and walks the agent through npm's
browser-based 2FA approval. If npm rejects the name as too similar to an existing package, it switches to a scoped
package instead of guessing again.

It is an [Agent Skill](https://agentskills.io) (a `SKILL.md` plus a small helper), so it works in Claude Code, Codex,
Cursor and other agents that load skills.

## How it works

| Step | What happens |
|---|---|
| **Name** | Check the registry for a free name; on `E403 Package name too similar`, fall back to `@<npm-user>/<name>` with public access |
| **Prepare** | `package.json` metadata, a root `README.md` with absolute image URLs, license, `files`, and a valid `bin` mapping |
| **Verify** | `npm ci`, tests, typecheck, `npm pack --dry-run`, and a scratch install from the packed tarball |
| **Commit and push** | After exact-version approval, push the release commit and verify its SHA on the remote before publishing |
| **Publish** | `npm publish` with the user's browser 2FA approval; the PTY helper keeps the link visible while the user opens it manually |
| **Verify** | Registry version and `readme` field, plus an `npx` smoke test from a clean directory |

The README step matters because npm takes the README from the published tarball and a published version cannot be
edited. If the registry ends up without a README, the skill bumps a patch version instead of trying to reuse the old one.

## Quick start

```bash
npx skills add illescasDaniel/npm-publishing-skill
```

It asks which agents to install for and whether to install into the current project or globally. Non-interactive:
`npx skills add illescasDaniel/npm-publishing-skill -a claude-code -y`, plus `-g` for global.

<details>
<summary>Manual installation</summary>

Copy the `skills/npm-publishing` folder into your agent's skills directory.

| | Project | All your projects |
|---|---|---|
| Codex | `.agents/skills/npm-publishing/` | `~/.agents/skills/npm-publishing/` |
| Claude Code | `.claude/skills/npm-publishing/` | `~/.claude/skills/npm-publishing/` |
| Cursor | `.cursor/skills/npm-publishing/` | `~/.cursor/skills/npm-publishing/` |

</details>

## Requirements and limits

- Node.js and npm with web-based 2FA (`npm login`, `npm whoami`).
- An npm account with 2FA enabled for the publish. The agent cannot approve the prompt for you.
- Python 3.8+ for `scripts/publish-with-2fa.py`, which only uses the standard library.
- Published versions are immutable; the skill verifies and bumps instead of reusing them.
- Registry propagation and the npm page can lag a few minutes behind the publish.

## Evaluation

No automated skill evaluation was run for this revision. See [docs/evaluation.md](docs/evaluation.md).

## Tests

The PTY helper has offline tests; the instructions themselves are not automatically tested.

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT, see [LICENSE](LICENSE).
