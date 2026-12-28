# ruff: noqa: E501
"""QuantForg email design system.

One layout and a small set of blocks render every email the product sends,
as HTML and as plain text, so all emails look and read the same.

Design rules (from Gmail/Apple Mail/Outlook rendering and accessibility
guidance): single 600px column, tables for layout, inline styles, system
fonts, 16px body text, one primary button (min 44px tall), WCAG AA contrast,
a hidden preheader, light design with a dark-mode stylesheet for clients that
support it, and a plain-text part for every message.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from typing import Literal

SITE = "https://www.quantforg.com"
LOGO = f"{SITE}/brand/quantforg-mark-256.png"

# QuantForg brand palette (dark only, like the app). All text pairs meet
# WCAG AA on their backgrounds.
C = {
    "page": "#061B35",
    "card": "#0A2748",
    "border": "#1C4166",
    "text": "#F5F8FF",
    "muted": "#A8C0D8",
    "subtle": "#86A2BE",
    "brand": "#061B35",
    "accent": "#00D4E0",
    "button_text": "#04121A",
    "link": "#5FDDE8",
    "code_bg": "#082039",
    "code_border": "#1E5A7A",
    "code_text": "#7DE7F0",
    "panel": "#08213E",
}
TONES = {
    "info": ("#5FDDE8", "#0B3452"),
    "success": ("#4ADE80", "#0B3A31"),
    "warning": ("#FBBF24", "#3A2E10"),
    "danger": ("#F87171", "#3E1A2A"),
}
FONT = (
    "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',"
    "Arial,sans-serif"
)
MONO = "'SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace"

Tone = Literal["info", "success", "warning", "danger"]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


# ---------------------------------------------------------------- blocks


@dataclass
class Block:
    def html(self) -> str:  # pragma: no cover - abstract
        raise NotImplementedError

    def text(self) -> str:  # pragma: no cover - abstract
        raise NotImplementedError


@dataclass
class Heading(Block):
    value: str

    def html(self) -> str:
        return (
            f'<h1 class="qf-text" style="margin:0 0 16px;font-family:{FONT};'
            f'font-size:24px;line-height:32px;font-weight:700;color:{C["text"]};'
            f'letter-spacing:-0.01em">{esc(self.value)}</h1>'
        )

    def text(self) -> str:
        return self.value + "\n" + "=" * min(len(self.value), 60)


@dataclass
class Paragraph(Block):
    """Plain text; **bold** segments are supported."""

    value: str
    muted: bool = False
    small: bool = False

    def _inline(self) -> str:
        parts = self.value.split("**")
        out = []
        for i, part in enumerate(parts):
            out.append(
                f'<strong style="color:{C["text"]};font-weight:600" class="qf-text">'
                f"{esc(part)}</strong>"
                if i % 2
                else esc(part)
            )
        return "".join(out)

    def html(self) -> str:
        color = C["muted"] if self.muted or self.small else C["text"]
        size = "14px;line-height:22px" if self.small else "16px;line-height:26px"
        cls = "qf-muted" if self.muted or self.small else "qf-text"
        return (
            f'<p class="{cls}" style="margin:0 0 16px;font-family:{FONT};'
            f'font-size:{size};color:{color}">{self._inline()}</p>'
        )

    def text(self) -> str:
        return self.value.replace("**", "")


@dataclass
class Button(Block):
    label: str
    url: str
    fallback_link: bool = False

    def html(self) -> str:
        btn = (
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
            'style="margin:8px 0 24px"><tr>'
            f'<td align="center" bgcolor="{C["accent"]}" class="qf-btn" '
            f'style="border-radius:10px;background:{C["accent"]}">'
            f'<a href="{esc(self.url)}" target="_blank" class="qf-btn-a" '
            f'style="display:inline-block;padding:14px 28px;font-family:{FONT};'
            f"font-size:16px;line-height:20px;font-weight:700;color:{C['button_text']};"
            f'text-decoration:none;border-radius:10px">{esc(self.label)}</a>'
            "</td></tr></table>"
        )
        if not self.fallback_link:
            return btn
        return btn + (
            f'<p class="qf-muted" style="margin:0 0 16px;font-family:{FONT};'
            f'font-size:13px;line-height:20px;color:{C["subtle"]}">'
            "If the button does not work, copy this link into your browser:<br>"
            f'<a href="{esc(self.url)}" style="color:{C["link"]};word-break:break-all">'
            f"{esc(self.url)}</a></p>"
        )

    def text(self) -> str:
        return f"{self.label}: {self.url}"


@dataclass
class Code(Block):
    """A one-time code, big and easy to copy."""

    value: str
    caption: str = ""

    def html(self) -> str:
        cap = (
            f'<p class="qf-muted" style="margin:10px 0 0;font-family:{FONT};'
            f'font-size:13px;line-height:20px;color:{C["subtle"]}">{esc(self.caption)}</p>'
            if self.caption
            else ""
        )
        return (
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            'border="0" style="margin:8px 0 24px"><tr><td align="center" '
            f'class="qf-code" style="background:{C["code_bg"]};border:1px solid '
            f'{C["code_border"]};border-radius:12px;padding:20px 16px">'
            f'<div class="qf-text" style="font-family:{MONO};font-size:34px;'
            f'line-height:40px;font-weight:700;letter-spacing:10px;color:{C["code_text"]}">'
            f"{esc(self.value)}</div>{cap}</td></tr></table>"
        )

    def text(self) -> str:
        return f"Your code: {self.value}" + (
            f"\n{self.caption}" if self.caption else ""
        )


@dataclass
class Details(Block):
    """Label/value rows, e.g. a receipt."""

    rows: list[tuple[str, str]]
    title: str = ""

    def html(self) -> str:
        head = (
            f'<p class="qf-muted" style="margin:0 0 8px;font-family:{FONT};'
            "font-size:12px;line-height:16px;font-weight:600;letter-spacing:0.06em;"
            f'text-transform:uppercase;color:{C["subtle"]}">{esc(self.title)}</p>'
            if self.title
            else ""
        )
        cells = []
        for i, (label, value) in enumerate(self.rows):
            top = "" if i == 0 else f"border-top:1px solid {C['border']};"
            cells.append(
                f'<tr><td class="qf-muted qf-border" style="{top}padding:10px 0;'
                f'font-family:{FONT};font-size:14px;line-height:20px;color:{C["muted"]}">'
                f"{esc(label)}</td>"
                f'<td align="right" class="qf-text qf-border" style="{top}padding:10px 0;'
                f"font-family:{FONT};font-size:14px;line-height:20px;font-weight:600;"
                f'color:{C["text"]}">{esc(value)}</td></tr>'
            )
        return (
            f'<div style="margin:0 0 24px">{head}'
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'border="0" class="qf-panel" style="background:{C["panel"]};'
            f'border:1px solid {C["border"]};border-radius:12px;padding:4px 16px">'
            f'{"".join(cells)}</table></div>'
        )

    def text(self) -> str:
        width = max((len(a) for a, _ in self.rows), default=0)
        lines = [f"{a.ljust(width)}  {b}" for a, b in self.rows]
        return ((self.title.upper() + "\n") if self.title else "") + "\n".join(lines)


@dataclass
class Callout(Block):
    value: str
    tone: Tone = "info"
    title: str = ""

    def html(self) -> str:
        fg, bg = TONES[self.tone]
        title = (
            f'<p style="margin:0 0 4px;font-family:{FONT};font-size:14px;'
            f'line-height:20px;font-weight:700;color:{fg}">{esc(self.title)}</p>'
            if self.title
            else ""
        )
        return (
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            'border="0" style="margin:0 0 24px"><tr>'
            f'<td class="qf-callout" style="background:{bg};border-left:4px solid {fg};'
            'border-radius:8px;padding:14px 16px">'
            f'{title}<p class="qf-text" style="margin:0;font-family:{FONT};'
            f'font-size:14px;line-height:22px;color:{C["text"]}">{esc(self.value)}</p>'
            "</td></tr></table>"
        )

    def text(self) -> str:
        return (f"{self.title}: " if self.title else "") + self.value


@dataclass
class Steps(Block):
    items: list[str]

    def html(self) -> str:
        rows = []
        for i, item in enumerate(self.items, 1):
            rows.append(
                '<tr><td valign="top" style="padding:0 12px 12px 0;width:28px">'
                f'<div class="qf-step" style="width:26px;height:26px;border-radius:13px;'
                f'background:{C["code_bg"]};border:1px solid {C["code_border"]};'
                f"text-align:center;font-family:{FONT};font-size:13px;line-height:26px;"
                f'font-weight:700;color:{C["link"]}">{i}</div></td>'
                f'<td valign="top" class="qf-text" style="padding:2px 0 12px;'
                f'font-family:{FONT};font-size:15px;line-height:23px;color:{C["text"]}">'
                f"{esc(item)}</td></tr>"
            )
        return (
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
            f'style="margin:0 0 16px">{"".join(rows)}</table>'
        )

    def text(self) -> str:
        return "\n".join(f"{i}. {x}" for i, x in enumerate(self.items, 1))


@dataclass
class Divider(Block):
    def html(self) -> str:
        return (
            f'<div class="qf-border" style="height:1px;line-height:1px;font-size:0;'
            f'background:{C["border"]};margin:8px 0 24px">&nbsp;</div>'
        )

    def text(self) -> str:
        return "-" * 40


@dataclass
class Quote(Block):
    """A quoted message, e.g. a support answer."""

    value: str
    author: str = ""

    def html(self) -> str:
        body = "<br>".join(esc(line) for line in self.value.splitlines())
        who = (
            f'<p class="qf-muted" style="margin:8px 0 0;font-family:{FONT};'
            f'font-size:13px;color:{C["subtle"]}">{esc(self.author)}</p>'
            if self.author
            else ""
        )
        return (
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            'border="0" style="margin:0 0 24px"><tr>'
            f'<td class="qf-panel" style="background:{C["panel"]};border:1px solid '
            f'{C["border"]};border-radius:12px;padding:16px"><p class="qf-text" style="margin:0;font-family:{FONT};'
            f'font-size:15px;line-height:24px;color:{C["text"]}">{body}</p>{who}'
            "</td></tr></table>"
        )

    def text(self) -> str:
        quoted = "\n".join("> " + line for line in self.value.splitlines())
        return quoted + (f"\n— {self.author}" if self.author else "")


# ---------------------------------------------------------------- layout


@dataclass
class Footer:
    reason: str = "You are receiving this email because you have a QuantForg account."
    preferences_url: str | None = None
    unsubscribe_url: str | None = None
    unsubscribe_label: str = "Unsubscribe"
    risk_note: bool = False
    links: list[tuple[str, str]] = field(
        default_factory=lambda: [
            ("Help centre", f"{SITE}/support"),
            ("Privacy", f"{SITE}/privacy"),
        ]
    )


RISK_NOTE = (
    "Trading gold and forex with leverage carries a high risk of loss. "
    "Past results do not guarantee future results. QuantForg provides software "
    "and education, not financial advice."
)


_DARK_CSS = f"""
:root {{ color-scheme: dark; supported-color-schemes: dark; }}
body,table,td,a {{ -webkit-text-size-adjust:100%; -ms-text-size-adjust:100%; }}
body {{ background:{C['page']} !important; }}
a {{ color:{C['link']}; }}
@media only screen and (max-width:620px) {{
  .qf-container {{ width:100% !important; }}
  .qf-pad {{ padding-left:20px !important; padding-right:20px !important; }}
  .qf-btn-a {{ display:block !important; }}
}}
"""


def render(
    *,
    subject: str,
    preheader: str,
    blocks: list[Block],
    footer: Footer,
) -> tuple[str, str]:
    """Return (html, text) for one email."""
    body = "".join(b.html() for b in blocks)
    # Pad the preheader so clients do not pull body text into the preview.
    filler = "&#847;&zwnj;&nbsp;" * 60
    footer_links = " &nbsp;·&nbsp; ".join(
        f'<a href="{esc(url)}" style="color:{C["subtle"]};text-decoration:underline">'
        f"{esc(label)}</a>"
        for label, url in footer.links
    )
    manage = []
    if footer.preferences_url:
        manage.append(
            f'<a href="{esc(footer.preferences_url)}" style="color:{C["subtle"]};'
            'text-decoration:underline">Email preferences</a>'
        )
    if footer.unsubscribe_url:
        manage.append(
            f'<a href="{esc(footer.unsubscribe_url)}" style="color:{C["subtle"]};'
            f'text-decoration:underline">{esc(footer.unsubscribe_label)}</a>'
        )
    manage_html = (
        f'<p class="qf-muted" style="margin:0 0 10px;font-family:{FONT};font-size:12px;'
        f'line-height:18px;color:{C["subtle"]}">{" &nbsp;·&nbsp; ".join(manage)}</p>'
        if manage
        else ""
    )
    risk_html = (
        f'<p class="qf-muted" style="margin:0 0 10px;font-family:{FONT};font-size:12px;'
        f'line-height:18px;color:{C["subtle"]}">{esc(RISK_NOTE)}</p>'
        if footer.risk_note
        else ""
    )
    page = f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="X-UA-Compatible" content="IE=edge">
<meta name="x-apple-disable-message-reformatting">
<meta name="format-detection" content="telephone=no,address=no,email=no,date=no,url=no">
<meta name="color-scheme" content="dark">
<meta name="supported-color-schemes" content="dark">
<title>{esc(subject)}</title>
<style>{_DARK_CSS}</style>
</head>
<body class="qf-page" bgcolor="{C['page']}" style="margin:0;padding:0;width:100%;background:{C['page']}">
<div style="display:none;max-height:0;max-width:0;overflow:hidden;opacity:0;mso-hide:all;font-size:1px;line-height:1px;color:{C['page']}">{esc(preheader)}{filler}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" class="qf-page" bgcolor="{C['page']}" style="background:{C['page']};background-image:radial-gradient(ellipse at top,#0D3A66 0%,{C['page']} 60%)">
<tr><td align="center" style="padding:32px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" class="qf-container" style="width:600px;max-width:600px">
<tr><td class="qf-pad" style="padding:0 8px 20px">
<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
<td style="padding-right:10px"><a href="{SITE}" target="_blank"><img src="{LOGO}" width="36" height="36" alt="QuantForg" style="display:block;border:0;outline:none;width:36px;height:36px;border-radius:9px"></a></td>
<td class="qf-text" style="font-family:{FONT};font-size:18px;line-height:24px;font-weight:700;color:{C['text']};letter-spacing:-0.01em">QuantForg</td>
</tr></table>
</td></tr>
<tr><td class="qf-card qf-pad" bgcolor="{C['card']}" style="background:{C['card']};border:1px solid {C['border']};border-top:3px solid {C['accent']};border-radius:16px;padding:36px 40px 20px">
{body}
</td></tr>
<tr><td class="qf-pad" style="padding:24px 8px 0">
{risk_html}
<p class="qf-muted" style="margin:0 0 10px;font-family:{FONT};font-size:12px;line-height:18px;color:{C['subtle']}">{esc(footer.reason)}</p>
{manage_html}
<p class="qf-muted" style="margin:0 0 10px;font-family:{FONT};font-size:12px;line-height:18px;color:{C['subtle']}">{footer_links}</p>
<p class="qf-muted" style="margin:0;font-family:{FONT};font-size:12px;line-height:18px;color:{C['subtle']}">© QuantForg · Gold trading automation and forex education</p>
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>"""

    text_parts = [b.text() for b in blocks]
    tail = ["", "—", "QuantForg · " + SITE]
    if footer.risk_note:
        tail.append(RISK_NOTE)
    tail.append(footer.reason)
    if footer.preferences_url:
        tail.append(f"Email preferences: {footer.preferences_url}")
    if footer.unsubscribe_url:
        tail.append(f"{footer.unsubscribe_label}: {footer.unsubscribe_url}")
    text = "\n\n".join(p for p in text_parts if p) + "\n" + "\n".join(tail) + "\n"
    return page, text
