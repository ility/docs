# Ility customer docs — instructions for AI agents

This repository is the customer-facing documentation for **Ility**, published by
Mintlify at [docs.ilitylabs.com](https://docs.ilitylabs.com). Every push to `main` deploys.

- Pages are MDX files with YAML frontmatter. Navigation and branding live in
  `docs.json`.
- The product lives in a separate repository, `ility/ility`. Ground every claim
  in that code: the UI copy in `apps/web`, the API in `apps/api`, and the specs
  in `docs/specs`. Don't document a feature from memory or from a plan.
- The changelog lives on ilitylabs.com: `src/content/changelog/` in `ility/ilitylabs`, see
  its `CONTENT.md`. Don't add a changelog page here; put a shipped change's entry in an
  ilitylabs PR, and keep the docs PR to the how-to pages.
- `api-reference/openapi.json` is generated. Don't edit it by hand. Run
  `python3 scripts/build-openapi.py <path to ility>/apps/api/openapi.json`, and
  change the curated list of operations in that script.
- Preview locally with `npx mint dev`, and check links with `npx mint broken-links`.

## Git and Markdown

These follow `ility/ility`, so agents work the same way in every Ility repo.
Read the standard before acting:

- Commits, branches, PRs: [`standards/git.md`](standards/git.md).
  Imperative subjects with no prefixes (no `docs:`), atomic commits,
  `claude/<name>` branches, never commit on `main`. PR bodies use
  `## Why` / `## What Changed` / `## How to Test`.
- **Review every PR you open, without asking first.** Open it as a draft,
  dispatch an independent reviewer, post its findings, fix or disposition
  each one, then mark it ready per
  [`standards/code-review.md`](standards/code-review.md).
- Markdown and MDX: [`standards/markdown.md`](standards/markdown.md).
  `npx markdownlint-cli2@0.17.2` runs markdownlint with `.markdownlint-cli2.jsonc`
  over every `.md` and `.mdx` file; CI runs it on every PR that touches them.
- `.claude/hooks/` enforces the mechanical parts (no commits on `main`, no
  conventional-commit prefixes, pinned force-pushes, Markdown lint after
  each edit, the review reminder). `.claude/settings.json` registers all of
  them for Claude Code. `.codex/hooks.json` registers all but the Markdown
  lint hook for Codex.

## Audience

Customers: people who test and fix websites, and the developers who connect Ility
to CI, scripts, and AI assistants. Not Ility's own engineers. Leave out internal
architecture, infrastructure, and anything only staff can do.

## Terminology

The [Ility glossary](https://app.notion.com/p/422c8f98de6681678388ecf554f1865a)
in Notion is the source of truth for product terms. The list below is the
subset these docs use most. Where the two differ, follow the glossary and
update this list in the same pull request.

- The product is **Ility**, with a capital I. The company is **Ility Labs**.
  Lowercase only in the logo, package names, URLs, and code.
- **Workspace**: the account a team shares. Not "organization" or "project".
- **Surface**: one thing Ility tests, today always a website. The API addresses
  the website behind a surface as a **domain**, by its slug.
- **Issue** and **instance**: one problem with one fix, and each place it appears.
- Roles are **owner**, **member**, and **viewer**.
- Issue statuses are **Open**, **Resolved**, **Won't fix**, and **False positive**.
- Severities are **critical**, **serious**, **moderate**, and **minor**.

## Style

The voice and tone guide for all Ility content is
[`standards/voice.md`](standards/voice.md). Read it before writing a page. The
points below are the ones that matter most here.

- US English. Active voice, second person ("you").
- Short sentences, one idea each. Sentence case for headings.
- Bold for UI labels, exactly as the app spells them: choose **Run scan**.
- Code formatting for URLs, paths, fields, and values.
- Don't promise prices, plan limits, or dates. Link to the app for anything
  billing-related.
