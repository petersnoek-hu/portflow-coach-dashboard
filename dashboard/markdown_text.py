"""A small, safe Markdown-to-HTML converter, without a dependency.

Used for the release notes (spec 020, R6), the AI advice (spec 059) and notes (spec 058). All text is escaped first;
only the supported formatting becomes HTML, so a model or a release note cannot put HTML, scripts or
links in the page. Anything else (tables, quotes, links) stays readable as plain text.
"""

import re

from markupsafe import Markup, escape

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*$")
BULLET_RE = re.compile(r"^[-*•]\s+(.*)$")
NUMBERED_RE = re.compile(r"^\d+[.)]\s+(.*)$")
RULE_RE = re.compile(r"^(?:-{3,}|\*{3,}|_{3,})$")
CODE_SPAN_RE = re.compile(r"(`[^`]+`)")
BOLD_RE = re.compile(r"\*\*(?!\s)(.+?)(?<!\s)\*\*|__(?!\s)(.+?)(?<!\s)__")
ITALIC_RE = re.compile(r"(?<![\w*])\*(?![\s*])([^*]+?)(?<!\s)\*(?![\w*])")


def _inline(line: str) -> str:
    """Escaped text with `code`, **bold** and *italic*; nothing is changed inside a code span."""
    parts = []
    for i, piece in enumerate(CODE_SPAN_RE.split(line)):
        if i % 2:
            parts.append(f"<code>{escape(piece[1:-1])}</code>")
            continue
        html = str(escape(piece))
        html = BOLD_RE.sub(lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", html)
        parts.append(ITALIC_RE.sub(r"<em>\1</em>", html))
    return "".join(parts)


def to_html(text: str | None, *, line_breaks: bool = False, heading: str = "h3") -> Markup:
    """Markdown as simple HTML: paragraphs, headings (all as `heading`), bullet and numbered lists,
    a horizontal rule, **bold**, *italic*, `code` and fenced code blocks.

    line_breaks: a single newline inside a paragraph stays a line break (as the AI writes it);
    otherwise the lines of a paragraph are joined (Markdown's own rule, used for release notes)."""
    parts: list[str] = []
    items: list[str] = []
    list_tag = ""
    paragraph: list[str] = []
    code: list[str] | None = None

    def flush():
        nonlocal list_tag
        if items:
            parts.append(f"<{list_tag}>" + "".join(f"<li>{i}</li>" for i in items) + f"</{list_tag}>")
            items.clear()
        if paragraph:
            parts.append("<p>" + ("<br>\n" if line_breaks else " ").join(paragraph) + "</p>")
            paragraph.clear()

    def add_item(tag: str, content: str):
        nonlocal list_tag
        if paragraph or (items and list_tag != tag):
            flush()
        list_tag = tag
        items.append(_inline(content))

    for raw in (text or "").replace("\r\n", "\n").split("\n"):
        line = raw.strip()
        if line.startswith("```"):
            if code is None:          # opening fence: the block belongs after what came before
                flush()
                code = []
            else:
                parts.append("<pre><code>" + str(escape("\n".join(code))) + "</code></pre>")
                code = None
        elif code is not None:
            code.append(line)
        elif not line:
            flush()
        elif RULE_RE.match(line):
            flush()
            parts.append("<hr>")
        elif m := HEADING_RE.match(line):
            flush()
            parts.append(f"<{heading}>{_inline(m.group(2))}</{heading}>")
        elif m := BULLET_RE.match(line):
            add_item("ul", m.group(1))
        elif m := NUMBERED_RE.match(line):
            add_item("ol", m.group(1))
        else:
            if items and raw[:1] in (" ", "\t"):   # an indented line continues the list item
                items[-1] += " " + _inline(line)
                continue
            if items:
                flush()
            paragraph.append(_inline(line))
    if code is not None:
        parts.append("<pre><code>" + str(escape("\n".join(code))) + "</code></pre>")
    flush()
    return Markup("\n".join(parts))
