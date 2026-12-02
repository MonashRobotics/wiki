"""Build the robot catalogue on the Hardwares page from its front matter.

Each robot listed under `platforms:` in the page's front matter becomes a
clickable tile that opens a detail card (image + the standard asset fields).
Tiles are grouped by category and appear where the page has this marker:

    <!-- platforms -->

Registered in mkdocs.yml under `hooks:`. Card behaviour lives in
docs/javascripts/platforms.js, styling in docs/stylesheets/extra.css.

Editing robot data live-reloads under `mkdocs serve`, but MkDocs loads this
file only once: restart `mkdocs serve` after changing it.
"""

import html
import logging
import re

log = logging.getLogger("mkdocs.hooks.platforms")

GRID_MARKER = "<!-- platforms -->"

# The standard asset fields, in display order. Every robot must have all of them.
FIELDS = [
    "Asset ID",
    "Make",
    "Model",
    "Equipment Quantity",
    "Operational Status",
    "Teaching and/or Research Use",
    "Funding Source",
    "Manufacturing Year",
    "Academic Owner",
    "Collaboration Availability",
    "Lab Number",
]

# Fields limited to a fixed set of values, mapped to a badge colour (None = no badge).
ALLOWED = {
    "Operational Status": {
        "Operational": "ok",
        "Under maintenance": "warn",
        "Not In Use": "bad",
    },
    "Teaching and/or Research Use": {
        "Teaching": None,
        "Research": None,
        "Teaching & Research": None,
    },
    "Collaboration Availability": {"Yes": "ok", "No": "off"},
}

UNKNOWN = "TBC"

CLOSE_ICON = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19 6.41 17.59 5 12 '
    "10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 "
    '13.41 12z"/></svg>'
)


def on_page_markdown(markdown, page, **kwargs):
    if GRID_MARKER not in markdown:
        return markdown
    return markdown.replace(GRID_MARKER, _render_groups(_load(page)))


# --- Data -------------------------------------------------------------------


def _load(page):
    """Return [(category, [robot, ...]), ...], warning about non-standard entries."""
    src = page.file.src_uri
    slugs = set()
    groups = []
    for category, entries in (page.meta.get("platforms") or {}).items():
        robots = []
        for entry in entries or []:
            if not isinstance(entry, dict) or not entry.get("name"):
                log.warning("%s: an entry under '%s' has no name; skipped", src, category)
                continue
            name = str(entry["name"]).strip()
            robot = {
                "name": name,
                "image": entry.get("image"),
                "category": category,
                "slug": _unique_slug(name, slugs),
            }
            for key in sorted(set(entry) - {"name", "image"} - set(FIELDS)):
                log.warning("%s: %s has unknown field '%s'", src, name, key)
            for field in FIELDS:
                if field not in entry:
                    log.warning("%s: %s is missing '%s' (write TBC if unknown)", src, name, field)
                raw = entry.get(field)
                if field == "Asset ID" and isinstance(raw, (int, float)):
                    log.warning(
                        "%s: %s has an unquoted Asset ID; quote it so leading zeros are kept",
                        src, name,
                    )
                value = _normalise(raw)
                allowed = ALLOWED.get(field)
                if allowed and value != UNKNOWN and value not in allowed:
                    log.warning(
                        "%s: %s has %s '%s' (expected one of: %s, %s)",
                        src, name, field, value, ", ".join(allowed), UNKNOWN,
                    )
                robot[field] = value
            robots.append(robot)
        groups.append((category, robots))
    return groups


def _normalise(value):
    if value is None or str(value).strip() == "":
        return UNKNOWN
    if isinstance(value, bool):  # YAML reads bare Yes/No as booleans
        return "Yes" if value else "No"
    return str(value).strip()


def _unique_slug(name, taken):
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "platform"
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    taken.add(slug)
    return slug


# --- Rendering --------------------------------------------------------------

e = html.escape


def _value_html(field, value):
    if value.upper() == UNKNOWN:
        return f'<span class="platform-tbc">{UNKNOWN}</span>'
    badge = ALLOWED.get(field, {}).get(value)
    if badge:
        return f'<span class="platform-badge platform-badge--{badge}">{e(value)}</span>'
    return e(value)


def _img(robot, lazy=False):
    if not robot["image"]:
        return ""
    loading = ' loading="lazy"' if lazy else ""
    return f'<img src="{e(str(robot["image"]))}" alt="{e(robot["name"])}"{loading}>'


def _tile(robot):
    return (
        f'<button type="button" class="platform-tile" data-platform="{robot["slug"]}" '
        f'aria-haspopup="dialog">{_img(robot)}'
        f'<span class="platform-tile__name">{e(robot["name"])}</span></button>'
    )


def _card(robot):
    slug = robot["slug"]
    specs = "".join(
        f'<div class="platform-spec"><dt>{e(field)}</dt>'
        f"<dd>{_value_html(field, robot[field])}</dd></div>"
        for field in FIELDS
    )
    # The heading carries the slug as its id, so search results for a robot
    # link to #slug, which platforms.js turns into an open card.
    return "\n".join([
        f'<dialog class="platform-dialog" aria-labelledby="{slug}">',
        '<form method="dialog" class="platform-dialog__close-form">'
        f'<button class="platform-dialog__close" aria-label="Close" title="Close">{CLOSE_ICON}</button>'
        "</form>",
        f'<div class="platform-dialog__media">{_img(robot, lazy=True)}</div>',
        '<div class="platform-dialog__body">',
        f'<p class="platform-dialog__category">{e(robot["category"])}</p>',
        f'<h2 class="platform-dialog__title" id="{slug}">{e(robot["name"])}</h2>',
        f'<dl class="platform-specs">{specs}</dl>',
        "</div>",
        "</dialog>",
    ])


def _render_groups(groups):
    out = []
    for category, robots in groups:
        # One raw-HTML block per category; no blank lines inside it, or
        # Python-Markdown would end the block early.
        out += [
            f"## {category}",
            "",
            '<div class="platform-group">',
            '<div class="platform-grid">',
            *(_tile(r) for r in robots),
            "</div>",
            *(_card(r) for r in robots),
            "</div>",
            "",
        ]
    return "\n".join(out)
