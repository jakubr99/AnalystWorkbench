"""Treść z formatowaniem (HTML z edytora): oczyszczanie po stronie serwera, żeby nie dało się wkleić złośliwego kodu."""

import nh3

FILES_PREFIX = "/api/v1/files/"

_TAGS = {
    "p", "br", "strong", "b", "em", "i", "u", "s", "span", "mark", "h2", "h3", "h4", "ul", "ol", "li",
    "blockquote", "code", "pre", "a", "hr", "img",
    "table", "thead", "tbody", "tr", "th", "td", "colgroup", "col",
}  # fmt: skip
_ATTRIBUTES = {
    "*": {"style"},
    "a": {"href", "target"},
    "img": {"src", "alt", "width", "height"},
    "th": {"colspan", "rowspan", "colwidth"},
    "td": {"colspan", "rowspan", "colwidth"},
    "col": {"style"},
    "mark": {"data-color", "style"},
}
_STYLES = {"color", "background-color", "text-align", "width", "min-width"}


def _attribute_filter(tag: str, attr: str, value: str) -> str | None:
    # Grafiki tylko z magazynu plików aplikacji — żadnych zewnętrznych adresów ani data:.
    if tag == "img" and attr == "src":
        return value if value.startswith(FILES_PREFIX) else None
    return value


def looks_like_html(text: str) -> bool:
    return text.lstrip().startswith("<")


def sanitize_html(body: str | None) -> str | None:
    """Zwykły tekst zostaje bez zmian; HTML jest oczyszczany do bezpiecznego podzbioru."""
    if body is None or not looks_like_html(body):
        return body
    return nh3.clean(
        body,
        tags=_TAGS,
        attributes=_ATTRIBUTES,
        attribute_filter=_attribute_filter,
        url_schemes={"http", "https", "mailto"},
        filter_style_properties=_STYLES,
        link_rel="noopener noreferrer",
    )
