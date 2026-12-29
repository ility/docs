#!/usr/bin/env python3
"""Build api-reference/openapi.json from the app's full OpenAPI document.

The app (github.com/ility/ility) publishes every /v1 route in
apps/api/openapi.json, including routes that only the web app uses. The
customer API reference documents a curated subset: the routes an API key can
call to read results and start scans. This script copies those operations,
adds the summaries, descriptions, server, and auth scheme the reference
shows, and keeps only the component schemas they reference.

Usage:
    python3 scripts/build-openapi.py path/to/ility/apps/api/openapi.json

Rerun it whenever the app's API changes, and commit the result.
"""
import json
import sys
from pathlib import Path

# (path, method) -> (tag, summary, description)
OPERATIONS = {
    ("/v1/me/workspaces", "get"): (
        "Workspaces",
        "List workspaces",
        "Lists the workspaces the caller belongs to. An API key only ever sees its own workspace.",
    ),
    ("/v1/surfaces", "get"): (
        "Surfaces",
        "List surfaces",
        "Lists the workspace's surfaces with each one's score, open issue count, and last scan.",
    ),
    ("/v1/surfaces/{id}", "get"): (
        "Surfaces",
        "Get a surface",
        "Returns one surface, including the domain it wraps and that domain's slug.",
    ),
    ("/v1/clients", "get"): (
        "Clients",
        "List clients",
        "Lists the workspace's clients by name, each with its active surfaces, their open issues by severity, and the last full-site scan. "
        "`open_issues` is `null` until a surface has been scanned or an issue is found. "
        "Use a client's `id` as `client_id` to filter surfaces, issues, and the issue export. "
        "Only Ility partners can add clients, so the list is empty in most workspaces. A person limited to some surfaces gets a `403`.",
    ),
    ("/v1/domains", "get"): (
        "Domains",
        "List domains",
        "Lists the websites in the workspace. Use a domain's `slug` with the other domain routes and its `id` to filter issues.",
    ),
    ("/v1/domains/{slug}", "get"): (
        "Domains",
        "Get a domain",
        "Returns one domain's settings, plan, and entitlements.",
    ),
    ("/v1/domains/{slug}/summary", "get"): (
        "Domains",
        "Get a domain summary",
        "Returns the domain's accessibility score and band, open issue counts by severity and WCAG level, page counts, and its last scan.",
    ),
    ("/v1/domains/{slug}/scan-auth", "get"): (
        "Domains",
        "Get a domain's scan login",
        "Returns how ility signs in to the domain's site before crawling and scanning it. "
        "The password is never returned: `has_password` says whether one is stored. "
        "`configured: false` means scans run as an anonymous visitor. "
        "`available: false` means scan logins aren't set up on this deployment.",
    ),
    ("/v1/domains/{slug}/scan-auth", "put"): (
        "Domains",
        "Set a domain's scan login",
        "Creates or replaces the domain's scan login. Use `basic` for HTTP basic auth, on every plan, or `form` to sign in through a login form, "
        "which needs the `true_user_auth` entitlement (Pro and Enterprise). "
        "A `form` login needs a `login_url` on the domain's site and a `logged_in_selector`. "
        "`password` is required the first time; omit it later to keep the stored one. "
        "Returns `403` for a viewer or for `form` without the entitlement, `400` for an off-site login URL or a missing logged-in check, "
        "and `503` when scan logins aren't available on this deployment.",
    ),
    ("/v1/domains/{slug}/scan-auth", "delete"): (
        "Domains",
        "Remove a domain's scan login",
        "Removes the domain's scan login. Later crawls and scans run as an anonymous visitor. Calling it when no login is set still succeeds.",
    ),
    ("/v1/domains/{slug}/scans", "get"): (
        "Scans",
        "List a domain's scans",
        "Lists scan runs for one domain, newest first.",
    ),
    ("/v1/domains/{slug}/scans", "post"): (
        "Scans",
        "Start a scan",
        "Queues a scan of the domain's pages and returns one scan run per engine. "
        "Omit the body to scan every active page with the domain's own WCAG target and engines. "
        "With an API key, the domain's plan must include API triggers, or the request fails with `403` and `reason: api_triggers_not_entitled`.",
    ),
    ("/v1/scans", "get"): (
        "Scans",
        "List scans",
        "Lists scan runs across the workspace, newest first. Filter by `status` (`active` means queued, running, or paused) or by domain slug.",
    ),
    ("/v1/activity", "get"): (
        "Scans",
        "List activity",
        "Lists scan runs and crawls across the workspace in one list, newest first. Each item has a `kind` of `scan` or `crawl`, and the run itself under the key of the same name: "
        "a scan in the shape List scans returns, a crawl as a crawl job. "
        "Filter by `status` (`active` means not yet finished: queued, running, or paused for a scan; queued or running for a crawl) or by domain slug. "
        "Scans older than your plan's history window are left out. "
        "Paginate with `page` and `limit` (default 50, up to 100); `total` counts every match.",
    ),
    ("/v1/scans/{id}", "get"): (
        "Scans",
        "Get a scan",
        "Returns one scan run with its status, page counts, score, and timing. Poll it to follow a scan you started.",
    ),
    ("/v1/scans/{id}/pages", "get"): (
        "Scans",
        "List a scan's pages",
        "Lists the pages in one scan run with each page's result, score, and any failure reason.",
    ),
    ("/v1/issues", "get"): (
        "Issues",
        "List issues",
        "Lists issues across the workspace. Without a `status` filter, only open issues are returned. Paginate with `page` and `limit`; `total` counts every match.",
    ),
    ("/v1/issues/export", "get"): (
        "Issues",
        "Export issues",
        "Returns every issue the filters match as one CSV or JSON file, with no paging. Takes the same filters and sort as List issues, plus `format`: `csv` (the default) or `json`. One export holds up to 20,000 issues; `X-Ility-Truncated` says when more matched. Limited to 10 exports a minute per workspace.",
    ),
    ("/v1/issues/{id}", "get"): (
        "Issues",
        "Get an issue",
        "Returns one issue with its rule, WCAG criteria, severity, status, assignee, and page and instance counts.",
    ),
    ("/v1/issues/{id}", "patch"): (
        "Issues",
        "Update an issue",
        "Changes an issue's status, assignee, labels, or external link. Send `label_ids` as the issue's full set of labels. A status change can carry a short note, which appears on the timeline.",
    ),
    ("/v1/issues/{id}/instances", "get"): (
        "Issues",
        "List an issue's instances",
        "Lists every place the issue appears: the page, the element's selector, and its markup.",
    ),
    ("/v1/issues/{id}/fix-prompt", "get"): (
        "Issues",
        "Get a fix prompt",
        "Returns a ready-made prompt that describes the issue, the failing markup, and how to fix it, for a coding assistant working in the site's codebase.",
    ),
    ("/v1/issues/{id}/share-links", "post"): (
        "Issues",
        "Create a share link",
        "Creates a link to the issue that chat and work apps unfurl as a preview card: title, severity, status, WCAG criteria, site, and counts. Opening the link still needs sign-in. The `url` is returned once; each call makes a new link.",
    ),
    ("/v1/issues/{id}/recheck", "post"): (
        "Issues",
        "Re-check an issue",
        "Rescans the pages where the issue appears. With an API key, the domain's plan must include API triggers.",
    ),
    ("/v1/audit-events", "get"): (
        "Audit log",
        "Read the audit log",
        "Lists privileged actions in the workspace, newest first, such as creating an API key or deleting a site. "
        "Pass `format=csv` for a file; its `X-Ility-Next-Cursor` header holds the next cursor. "
        "Returns up to 500 rows as JSON or 5,000 as CSV unless you set `limit`. "
        "Only a key created by a workspace owner can read it; any other gets a `403`.",
    ),
    ("/v1/labels", "get"): (
        "Issues",
        "List labels",
        "Lists the workspace's issue labels by name, with each one's color, description, and how many issues you can see carry it. Filter issues by a label's `id`.",
    ),
}

TAG_ORDER = ["Workspaces", "Surfaces", "Clients", "Domains", "Scans", "Issues", "Audit log"]


def collect_refs(node, found):
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
            found.add(ref.rsplit("/", 1)[1])
        for value in node.values():
            collect_refs(value, found)
    elif isinstance(node, list):
        for value in node:
            collect_refs(value, found)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    source = json.loads(Path(sys.argv[1]).read_text())
    schemas = source.get("components", {}).get("schemas", {})

    paths: dict = {}
    for (path, method), (tag, summary, description) in OPERATIONS.items():
        try:
            operation = dict(source["paths"][path][method])
        except KeyError:
            sys.exit(f"{method.upper()} {path} is missing from {sys.argv[1]}")
        operation.update(tags=[tag], summary=summary, description=description)
        paths.setdefault(path, {})[method] = operation

    # Keep only the schemas the chosen operations reach, following nested refs.
    keep: set = set()
    pending: set = set()
    collect_refs(paths, pending)
    while pending:
        name = pending.pop()
        if name in keep:
            continue
        keep.add(name)
        collect_refs(schemas[name], pending)

    document = {
        "openapi": source.get("openapi", "3.1.0"),
        "info": {
            "title": "ility API",
            "version": source.get("info", {}).get("version", "1.0.0"),
            "description": "Read accessibility results and start scans in your ility workspace.",
        },
        "servers": [{"url": "https://app.ilitylabs.com"}],
        "security": [{"apiKey": []}],
        "tags": [{"name": tag} for tag in TAG_ORDER],
        "paths": paths,
        "components": {
            "securitySchemes": {
                "apiKey": {
                    "type": "http",
                    "scheme": "bearer",
                    "description": "An ility API key, such as `ilk_1a2b3c4d_…`. Workspace owners create keys under Settings → API keys.",
                }
            },
            "schemas": {name: schemas[name] for name in sorted(keep)},
        },
    }
    out = Path(__file__).resolve().parent.parent / "api-reference" / "openapi.json"
    out.write_text(json.dumps(document, indent=2) + "\n")
    print(f"Wrote {len(OPERATIONS)} operations and {len(keep)} schemas to {out}")


if __name__ == "__main__":
    main()
