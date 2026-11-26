"""Render untrusted MIME HTML with an allowlist for sandboxed email preview.

Raw PEC evidence is NEVER modified. The HTML preview is deliberately ephemeral;
no active content, remote requests, forms, tracking images, or CSS URL loads.
"""
from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit, unquote

MAX_HTML_BYTES = 1_000_000
ALLOWED_TAGS = frozenset('a abbr b blockquote br caption center cite code dd del div dl dt em font h1 h2 h3 h4 h5 h6 hr i img li ol p pre s small span strong sub sup table tbody td th thead tfoot tr u ul'.split())
VOID_TAGS = {'br', 'hr', 'img'}
BLOCKED_CONTAINERS = frozenset('script style iframe frameset object embed form svg math template noscript video audio textarea select button head'.split())
STYLE_PROPERTIES = frozenset('color background-color font-family font-size font-weight font-style text-decoration text-align line-height letter-spacing vertical-align border border-top border-bottom border-left border-right border-color border-width border-style border-radius border-collapse border-spacing padding padding-top padding-bottom padding-left padding-right margin margin-top margin-bottom margin-left margin-right width max-width min-width height max-height min-height display white-space word-break overflow-wrap list-style-type'.split())
STYLE_VALUE = re.compile(r'^[\w\s#%.,()+/\-]+$')
SAFE_IMAGE = re.compile(r'^data:image/(?:png|jpeg|gif|webp);base64,[A-Za-z0-9+/=]{1,400000}$', re.I)


def sanitize_style(value: str) -> str:
    result = []
    for part in value[:5000].split(';'):
        if ':' not in part:
            continue
        prop, val = (x.strip() for x in part.split(':', 1))
        if prop.lower() in STYLE_PROPERTIES and STYLE_VALUE.fullmatch(val) and 'url(' not in val.lower() and 'expression' not in val.lower():
            result.append(f'{prop.lower()}:{val}')
    return ';'.join(result)


class EmailHtmlSanitizer(HTMLParser):
    def __init__(self, inline_images=None, *, allow_links=True):
        self.allow_links = allow_links
        self.inline_images = inline_images or {}
        super().__init__(convert_charrefs=True)
        self.result: list[str] = []
        self.blocked = 0
        self.size = 0

    def _append(self, value: str):
        if self.size >= MAX_HTML_BYTES:
            return
        value = value[:MAX_HTML_BYTES - self.size]
        self.result.append(value)
        self.size += len(value)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in BLOCKED_CONTAINERS:
            self.blocked += 1
            return
        if self.blocked or tag not in ALLOWED_TAGS:
            return
        safe: list[tuple[str, str]] = []
        if tag == 'a':
            safe.extend([('target', '_blank'), ('rel', 'noopener noreferrer nofollow')])
        for key, val in attrs:
            key = key.lower()
            val = (val or '').strip()
            if key == 'style':
                css = sanitize_style(val)
                if css:
                    safe.append(('style', css))
            elif key in {'title', 'alt'}:
                safe.append((key, val[:500]))
            elif key in {'width', 'height'} and tag in {'table', 'td', 'th', 'img'} and re.fullmatch(r'\d{1,4}%?', val):
                safe.append((key, val))
            elif key in {'colspan', 'rowspan'} and tag in {'td', 'th'} and re.fullmatch(r'\d{1,2}', val):
                safe.append((key, val))
            elif key == 'href' and tag == 'a' and self.allow_links and len(val) <= 2048:
                try:
                    parsed = urlsplit(val)
                    if parsed.scheme.lower() in {'https', 'http', 'mailto'} and not any(ord(ch) < 32 for ch in val):
                        safe.append((key, val))
                except ValueError:
                    pass
            elif key == 'src' and tag == 'img':
                if val.lower().startswith('cid:'):
                    val = self.inline_images.get(unquote(val[4:]).strip('<>'), '')
                if SAFE_IMAGE.fullmatch(val):
                    safe.append((key, val))
        self._append('<' + tag + ''.join(f' {k}="{escape(v, quote=True)}"' for k, v in safe) + '>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in BLOCKED_CONTAINERS:
            self.blocked = max(0, self.blocked - 1)
            return
        if not self.blocked and tag in ALLOWED_TAGS and tag not in VOID_TAGS:
            self._append(f'</{tag}>')

    def handle_data(self, data):
        if not self.blocked:
            self._append(escape(data, quote=False))


def sanitize_html(value: str, inline_images=None, *, allow_links=True) -> str:
    renderer = EmailHtmlSanitizer(inline_images, allow_links=allow_links)
    renderer.feed(value[:MAX_HTML_BYTES * 2])
    renderer.close()
    return ''.join(renderer.result)
