"""HTML z AWB → XHTML formatu `storage` Confluence (ADR-31) — skryptem, bez makr.

Format `storage` to XHTML: każdy znacznik musi być domknięty (`<br />`), a encje nazwane HTML (np. `&nbsp;`) nie są
dozwolone — tekst i atrybuty kodujemy jako XML. Przepuszczamy tylko znaczniki, które Confluence rozumie bez makr;
nieznane znaczniki pomijamy, zostawiając ich tekst. Wejście jest już oczyszczone (`services/content.sanitize_html`).
"""

from html import escape
from html.parser import HTMLParser

ALLOWED = {
    "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "strong", "b", "em", "i", "u", "s", "sub", "sup",
    "a", "br", "hr", "table", "thead", "tbody", "tr", "th", "td", "code", "pre", "blockquote",
}  # fmt: skip
VOID = {"br", "hr"}
BLOCK = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "table", "pre", "blockquote"}
ATTRS = {"a": {"href"}, "th": {"colspan", "rowspan"}, "td": {"colspan", "rowspan"}}
_SAFE_SCHEMES = ("http://", "https://", "mailto:", "/", "#")


def _xml(value: str) -> str:
    return escape(value, quote=True).replace("&#x27;", "&#39;")


class _Converter(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.stack: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag not in ALLOWED:
            return
        kept = []
        for name, value in attrs:
            if name in ATTRS.get(tag, ()) and value is not None:
                if name == "href" and not value.strip().lower().startswith(_SAFE_SCHEMES):
                    continue
                kept.append(f' {name}="{_xml(value)}"')
        if tag in VOID:
            self.out.append(f"<{tag}{''.join(kept)} />")
            return
        # Niedomknięte <li> i <p> (dozwolone w HTML) domykamy przed kolejnym elementem blokowym.
        if self.stack and self.stack[-1] == tag and tag in ("li", "p"):
            self.handle_endtag(tag)
        elif self.stack and self.stack[-1] == "p" and tag in BLOCK:
            self.handle_endtag("p")
        self.out.append(f"<{tag}{''.join(kept)}>")
        self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in ALLOWED and tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag not in ALLOWED or tag in VOID or tag not in self.stack:
            return
        while self.stack:
            top = self.stack.pop()
            self.out.append(f"</{top}>")
            if top == tag:
                break

    def handle_data(self, data):
        self.out.append(_xml(data))

    def close(self):
        super().close()
        while self.stack:
            self.out.append(f"</{self.stack.pop()}>")


def html_to_storage(value: str | None) -> str:
    """XHTML `storage` z HTML; tekst bez znaczników trafia do akapitu."""
    if not value or not value.strip():
        return ""
    if "<" not in value:
        return f"<p>{_xml(value.strip())}</p>"
    conv = _Converter()
    conv.feed(value)
    conv.close()
    return "".join(conv.out)
