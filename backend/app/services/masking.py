"""Maskowanie danych osobowych przed wysłaniem treści do modelu — skrypt, odwracalny (ADR-15, Z8-4).

Zastępuje: PESEL (każdy 11-cyfrowy numer — także z błędną sumą kontrolną, bo to wciąż wygląda na dane osoby),
numer rachunku (NRB/IBAN), numer dowodu osobistego, e-mail, telefon, imiona i nazwiska uczestników (z nagłówka
i z mówców) oraz osoby wskazane zwrotem „pan/pani Imię Nazwisko”. Ten sam ciąg dostaje zawsze ten sam znacznik
(`[OSOBA-1]`), więc model widzi, że chodzi o tę samą osobę. Mapa zamian żyje tylko w pamięci operacji —
w bazie zapisujemy wynik po odmaskowaniu, a model nigdy nie widzi oryginału.

Ograniczenie (opisane w dokumentacji): reguły nie wykryją nazwiska spoza listy uczestników bez zwrotu „pan/pani”
ani odmienionej formy imienia („Pawła”, „Kasia”).
"""

import re
from dataclasses import dataclass, field

_PESEL = re.compile(r"(?<!\d)\d{11}(?!\d)")
_NRB = re.compile(r"\b(?:PL\s?)?\d{2}(?:\s?\d{4}){6}\b")
_ID_CARD = re.compile(r"\b[A-Z]{3}\s?\d{6}\b")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_PHONE = re.compile(r"(?<![\d-])(?:\+48[\s-]?)?\d{3}[\s-]\d{3}[\s-]\d{3}(?![\d-])")
_NAME_WORD = r"[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+(?:-[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)?"
_HONORIFIC = re.compile(rf"\b(?:[Pp]an|[Pp]ani|[Pp]anu|[Pp]anem|[Pp]anią|[Pp]ana)\s+({_NAME_WORD}\s+{_NAME_WORD})")
_TOKEN = re.compile(r"\[(?:PESEL|NRB|DOWOD|EMAIL|TELEFON|OSOBA|DANE)-\d+\]")


_CANDIDATE = re.compile(rf"(?<![\w\[])({_NAME_WORD}\s+{_NAME_WORD})(?![\w\]])")
# Pary słów z wielkiej litery, które zwykle nie są osobami (początki zdań, nazwy działów i dokumentów).
_NOT_PEOPLE = {"Dzień", "Dobry", "Dobra", "Tak", "Nie", "Jasne", "Czyli", "Data", "Godzina", "Temat", "Typ"}


def name_suggestions(texts: list[str], known: list[str], limit: int = 12) -> list[str]:
    """Podpowiedzi do ręcznego maskowania: „Imię Nazwisko” w treści, którego nie ma na liście osób (skrypt, bez AI)."""
    known_words = {w for name in known for w in name.split()}
    counts: dict[str, int] = {}
    for text in texts:
        for m in _CANDIDATE.finditer(text or ""):
            words = m.group(1).split()
            if words[0] in _NOT_PEOPLE or words[1] in _NOT_PEOPLE or set(words) <= known_words:
                continue
            counts[m.group(1)] = counts.get(m.group(1), 0) + 1
    return [n for n, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))][:limit]


def pesel_checksum_ok(value: str) -> bool:
    weights = (1, 3, 7, 9, 1, 3, 7, 9, 1, 3)
    digits = [int(c) for c in value]
    return (10 - sum(w * d for w, d in zip(weights, digits, strict=False)) % 10) % 10 == digits[10]


@dataclass
class Masker:
    """Maskuje teksty jednego źródła; `unmask` odwraca zamiany w wyniku modelu."""

    people: list[str] = field(default_factory=list)
    terms: list[str] = field(default_factory=list)  # dowolne wartości wskazane przez analityka (znacznik [DANE-n])
    _forward: dict[tuple[str, str], str] = field(default_factory=dict)
    _reverse: dict[str, str] = field(default_factory=dict)
    _counters: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Pełne imię i nazwisko najpierw; samo imię uczestnika dostaje ten sam znacznik co pełna forma.
        full = sorted({p.strip() for p in self.people if p and len(p.split()) >= 2}, key=len, reverse=True)
        self._full_names = full
        self._terms = sorted({t.strip() for t in self.terms if t and t.strip()}, key=len, reverse=True)
        self._first_names: dict[str, str] = {}
        for name in full:
            first = name.split()[0]
            if len(first) >= 3:
                self._first_names.setdefault(first, name)

    def _token(self, kind: str, original: str) -> str:
        key = (kind, original)
        if key not in self._forward:
            n = self._counters.get(kind, 0) + 1
            self._counters[kind] = n
            token = f"[{kind}-{n}]"
            self._forward[key] = token
            self._reverse[token] = original
        return self._forward[key]

    def _person(self, name: str) -> str:
        return self._token("OSOBA", name)

    def mask(self, text: str | None) -> str | None:
        if not text:
            return text
        out = text
        for term in self._terms:
            out = re.sub(rf"(?<!\w){re.escape(term)}(?!\w)", lambda m: self._token("DANE", m.group(0)), out, flags=re.I)
        out = _EMAIL.sub(lambda m: self._token("EMAIL", m.group(0)), out)
        out = _NRB.sub(lambda m: self._token("NRB", m.group(0)), out)
        out = _PESEL.sub(lambda m: self._token("PESEL", m.group(0)), out)
        out = _PHONE.sub(lambda m: self._token("TELEFON", m.group(0)), out)
        out = _ID_CARD.sub(lambda m: self._token("DOWOD", m.group(0)), out)
        out = _HONORIFIC.sub(lambda m: m.group(0).replace(m.group(1), self._person(m.group(1))), out)
        for name in self._full_names:
            # Znacznik nadawany dopiero przy trafieniu — inaczej licznik rósłby dla osób spoza tekstu.
            out = re.sub(rf"\b{re.escape(name)}\b", lambda _m, n=name: self._person(n), out)
        for first, full in self._first_names.items():
            out = re.sub(rf"\b{re.escape(first)}\b", lambda _m, f=full: self._person(f), out)
        return out

    def mask_all(self, value):
        """Maskuje teksty w liście lub słowniku (rekurencyjnie); inne wartości bez zmian."""
        if isinstance(value, str):
            return self.mask(value)
        if isinstance(value, list):
            return [self.mask_all(v) for v in value]
        if isinstance(value, dict):
            return {k: self.mask_all(v) for k, v in value.items()}
        return value

    def mask_speaker(self, speaker: str | None) -> str | None:
        if not speaker:
            return speaker
        if speaker in self._full_names:
            return self._person(speaker)
        return self.mask(speaker)

    def unmask(self, value):
        """Odwraca zamiany w tekście, liście lub słowniku (rekurencyjnie)."""
        if isinstance(value, str):
            return _TOKEN.sub(lambda m: self._reverse.get(m.group(0), m.group(0)), value)
        if isinstance(value, list):
            return [self.unmask(v) for v in value]
        if isinstance(value, dict):
            return {k: self.unmask(v) for k, v in value.items()}
        return value

    @property
    def replacements(self) -> dict[str, int]:
        """Liczba zamaskowanych wartości wg rodzaju — do podglądu „jak widzi model”."""
        return dict(self._counters)
