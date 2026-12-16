#!/usr/bin/env python3
"""
Generate Metanorma bibliography entries from a BibTeX file,
formatted in Springer LNCS (MathPhys) style, with numeric citation tags.
"""

import os
import re
import unicodedata
import bibtexparser
from bibtexparser.model import Entry

BIB_FILE = "white-paper/references/bibliography.bib"  # changed: paths
OUT_FILE = "white-paper/sections/annex-bibliography.adoc"
DOC_FILE = "white-paper/document.adoc"

ACCENTS = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", "c": "\u0327"}


def clean(text: str) -> str:
    """Remove common LaTeX commands and braces for plain-text output."""
    if not text:
        return ""
    # changed: LaTeX accents, escapes and dashes
    text = re.sub(r"\\([\"'`^~c])\s*\{?\s*(\\i|[A-Za-z])\}?",
                  lambda m: unicodedata.normalize("NFC", m.group(2).replace("\\i", "i") + ACCENTS[m.group(1)]), text)
    text = text.replace("\\&amp;", "&").replace("\\&", "&").replace("\\_", "_").replace("\\{", "").replace("\\}", "")
    text = re.sub(r"\\[a-zA-Z]+\s*", "", text)          # \command
    text = re.sub(r"[{}]", "", text)                     # braces
    text = text.replace("---", "—").replace("--", "–")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def format_authors(author_field: str) -> str:
    """
    Convert BibTeX author list to LNCS style:
    "Last1, F., Last2, F.M., Last3, F."
    """
    if not author_field:
        return ""

    # Split on ' and '
    raw_authors = re.split(r"\s+and\s+", author_field, flags=re.IGNORECASE)
    formatted = []

    for a in raw_authors:
        a = a.strip()
        # changed: organisation as author, e.g. {ISO}
        if a.startswith("{") and a.endswith("}") and a.count("{") == 1:
            formatted.append(clean(a))
            continue
        protected = re.search(r"\s\{([^{}]+)\}$", a) if "," not in a else None  # changed: e.g. {De Luca}
        a = clean(a)
        if not a:
            continue

        # Handle "Last, First" or "First Last"
        if protected:
            last = clean(protected.group(1))
            first = a[: len(a) - len(last)].strip()
        elif "," in a:
            last, first = [x.strip() for x in a.split(",", 1)]
        else:
            parts = a.split()
            if len(parts) == 1:
                last, first = parts[0], ""
            else:
                i = len(parts) - 1  # changed: particles (van, de) belong to the surname
                while i > 1 and parts[i - 1][0].islower():
                    i -= 1
                last = " ".join(parts[i:])
                first = " ".join(parts[:i])

        # Initials only
        initials = "".join(
            p[0].upper() + "." for p in re.split(r"[\s\-]+", first) if p
        )
        if initials:
            formatted.append(f"{last}, {initials}")
        else:
            formatted.append(last)

    if not formatted:
        return ""

    # LNCS: up to all authors, separated by commas, last one also with comma
    return ", ".join(formatted)


def get_field(entry: Entry, *keys: str, raw: bool = False) -> str:
    """Return the first matching field (case-insensitive)."""
    fields = {f.key.lower(): f.value for f in entry.fields}
    for k in keys:
        if k.lower() in fields:
            return fields[k.lower()] if raw else clean(fields[k.lower()])  # changed: raw keeps braces
    return ""


def format_entry(entry: Entry) -> str:
    """Return a single LNCS-formatted reference string (without the Metanorma wrapper)."""
    etype = entry.entry_type.lower()
    authors = format_authors(get_field(entry, "author", raw=True))  # changed: editor is not the author
    title = get_field(entry, "title").replace("*", "{asterisk}")    # changed: no AsciiDoc bold
    year = get_field(entry, "year")
    doi = get_field(entry, "doi")
    url = get_field(entry, "url")

    parts = []

    if authors:
        parts.append(f"{authors}:")

    # changed: LNCS web source "Author: Title, URL"
    if (etype in ("misc", "online", "electronic", "software") and url
            and not get_field(entry, "publisher", "howpublished", "note", "version")):
        return " ".join(parts + [f"{title}, {url}"])

    if title:
        parts.append(f"{title}.")  # changed: no italics

    # ----- type-specific core -----
    if etype in ("article",):
        journal = get_field(entry, "journal")
        volume = get_field(entry, "volume")
        number = get_field(entry, "number")
        pages = get_field(entry, "pages").replace("--", "–").replace("-", "–")

        # changed: LNCS "Publication Title. Volume, Issue, Pages (Year)"
        numbers = ", ".join(n for n in (volume, number, pages or get_field(entry, "article-number", "eid")) if n)
        if journal:
            parts.append(f"{journal}.")
        if numbers:
            parts.append(numbers + ".")

    elif etype in ("inproceedings", "conference", "incollection", "inbook"):
        booktitle = get_field(entry, "booktitle")
        series = get_field(entry, "series")
        volume = get_field(entry, "volume")
        pages = get_field(entry, "pages").replace("--", "–").replace("-", "–")
        publisher = get_field(entry, "publisher")
        address = get_field(entry, "address")
        editor = format_authors(get_field(entry, "editor", raw=True))

        # changed: LNCS "In: Editor (eds.) Booktitle, Series, vol. x, pp. y–z." (no default "LNCS")
        core = [f"In: {editor} (eds.) {booktitle}" if editor else f"In: {booktitle}"] if booktitle else []
        core += [series] if series else []
        core += [f"vol. {volume}"] if volume else []
        core += [f"pp. {pages}"] if pages else []
        if core:
            parts.append(", ".join(core) + ".")

        pub = []
        if publisher:
            pub.append(publisher)
        if address:
            pub.append(address)
        if pub:
            parts.append(", ".join(pub) + ".")

    elif etype in ("book", "proceedings"):
        publisher = get_field(entry, "publisher")
        address = get_field(entry, "address")
        series = get_field(entry, "series")
        volume = get_field(entry, "volume")

        if series or volume:
            ser = series or ""
            if volume:
                ser = (ser + ", " if ser else "") + f"vol. {volume}"
            if ser:
                parts.append(ser + ".")

        pub = []
        if publisher:
            pub.append(publisher)
        if address:
            pub.append(address)
        if pub:
            parts.append(", ".join(pub) + ".")

    elif etype in ("techreport", "manual", "mastersthesis", "phdthesis"):
        inst = get_field(entry, "institution", "school", "organization")
        # changed: own type, number and version instead of "Technical Report"
        version = get_field(entry, "version")
        info = ", ".join(i for i in (get_field(entry, "type"), get_field(entry, "number"),
                                     f"version {version}" if version else "") if i)
        if info:
            parts.append(info[0].upper() + info[1:] + ".")
        if inst:
            parts.append(", ".join(i for i in (inst, get_field(entry, "address")) if i) + ".")

    elif etype in ("software", "misc", "online", "electronic"):
        howpublished = get_field(entry, "howpublished")
        note = get_field(entry, "note")
        if howpublished:
            parts.append(howpublished + ".")
        if note:
            parts.append(note + ".")

    # year is almost always present
    if year:
        if len(parts) > 1 and parts[-1].endswith("."):
            parts[-1] = parts[-1][:-1]  # changed: no dot before the year
        parts.append(f"({year}).")

    # DOI / URL at the end (optional but useful)
    if doi:
        parts.append(f"https://doi.org/{doi}")
    elif url:
        parts.append(url)

    # Join and clean double spaces / stray dots
    result = " ".join(p for p in parts if p)
    result = re.sub(r"\s+\.", ".", result)
    result = re.sub(r"\.\.+", ".", result)
    result = re.sub(r"\s{2,}", " ", result).strip()
    return result


def cited_keys(path):
    """Keys cited as <<key>>, in order of appearance, following include:: recursively."""  # changed: new
    with open(path, encoding="utf-8") as f:
        text = f.read()
    keys = []
    for inc, ref in re.findall(r"^include::([^\[]+)\[|<<([^>,]+)", text, re.M):
        if inc:
            inc_path = os.path.join(os.path.dirname(path), inc)
            if os.path.exists(inc_path) and os.path.abspath(inc_path) != os.path.abspath(OUT_FILE):
                keys += cited_keys(inc_path)
        else:
            keys.append(ref.strip())
    return keys


def main():
    with open(BIB_FILE, "r", encoding="utf-8") as f:
        bib = bibtexparser.parse_string(f.read())

    # changed: sort entries in order of first citation
    cited = list(dict.fromkeys(cited_keys(DOC_FILE)))
    entries = sorted(bib.entries, key=lambda e: cited.index(e.key) if e.key in cited else len(cited))

    lines = []
    for entry in entries:
        key = entry.key
        formatted = format_entry(entry)
        # Numeric tag "1" for every entry: Metanorma renumbers them [1], [2], … in list order
        lines.append(f"* [[[{key}, 1]]], {formatted}")  # changed back: as in the old script

    # changed: overwrite instead of append (keeps the header)
    with open(OUT_FILE, "r", encoding="utf-8") as f:
        header = re.split(r"^\* \[\[\[", f.read(), maxsplit=1, flags=re.M)[0].rstrip() + "\n\n"
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(header + "\n\n".join(lines) + "\n")

    print(f"Wrote {len(lines)} LNCS-formatted entries to {OUT_FILE}")


if __name__ == "__main__":
    main()
