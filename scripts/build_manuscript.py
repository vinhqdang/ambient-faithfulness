"""Assemble the chapter manuscript from the section files in chapter/.

Order: title and author, abstract and keywords, Sections 1-7, declarations, references.
HTML comments (source notes for the author) are removed. Writes chapter/<NAME>.md and, when pandoc is
available, chapter/<NAME>.docx (and chapter/<NAME>.pdf when xelatex is).

Also checks that every in-text author-year citation has a reference-list entry and vice versa.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CH = ROOT / "chapter"
NAME = "Dang_LLM-faithfulness-AAL_chapter"  # output file stem: author, topic, document type

TITLE = ("Counterfactual Faithfulness of LLM Explanations in Context-Aware Activity Recognition: "
         "When Can an Ambient Assisted Living Agent Be Trusted to Act?")
AUTHOR_BLOCK = """**Quang-Vinh Dang**

British University Vietnam, Hung Yen, Vietnam

Email: vinh.dq4@buv.edu.vn · ORCID: 0000-0002-3877-8024"""


def strip_comments(text: str) -> str:
    text = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def split_top(text: str) -> dict[str, str]:
    """Split a file into its level-1 sections, keyed by heading text."""
    parts: dict[str, str] = {}
    for block in re.split(r"(?m)^(?=# )", text):
        if block.startswith("# "):
            parts[block.splitlines()[0][2:].strip()] = block.strip() + "\n"
    return parts


def fix_images(text: str) -> str:
    """Drop the alt text so pandoc does not add a second caption; the bold caption follows the image."""
    def repl(m: re.Match) -> str:
        width = "100%" if any(k in m.group(1) for k in ("fig1_", "fig2_", "fig3_", "alg")) else "85%"  # diagrams need the full width
        return f"![]({m.group(1)}){{width={width}}}"
    return re.sub(r"!\[[^\]]*\]\(([^)]+)\)", repl, text)


def size_tables(text: str) -> str:
    """Set pipe-table separator dashes in proportion to the widest cell, which pandoc reads as widths.

    A table whose source separator already has more than three dashes in some column keeps its widths.
    """
    lines = text.split("\n")
    out = list(lines)
    i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", lines[i + 1]):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            if any(len(d.strip(" :")) > 3 for d in lines[i + 1].strip("|").split("|")):
                i = j  # widths set by hand in the source
                continue
            rows = [lines[i]] + lines[i + 2:j]
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            n = len(cells[0])
            widths = [max(len(r[k]) if k < len(r) else 0 for r in cells) for k in range(n)]
            out[i + 1] = "|" + "|".join("-" * max(6, w) for w in widths) + "|"
            i = j
        else:
            i += 1
    return "\n".join(out)


def build() -> str:
    s13 = strip_comments((CH / "sections_1-3.md").read_text(encoding="utf-8"))
    s46 = strip_comments((CH / "sections_4-6.md").read_text(encoding="utf-8"))
    s7 = split_top(strip_comments((CH / "section_7_abstract.md").read_text(encoding="utf-8")))
    refs = strip_comments((CH / "references.md").read_text(encoding="utf-8"))
    sec7 = next(v for k, v in s7.items() if k.startswith("7 "))
    head = f"---\ntitle: \"{TITLE}\"\n---\n\n{AUTHOR_BLOCK}\n\n"
    body = [head, s7["Abstract"], s13, s46, sec7, s7["Declarations"], refs]
    return size_tables(fix_images("\n".join(b.strip() + "\n" for b in body)))


MONTHS = {"January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"}


def check_citations(md: str) -> list[str]:
    body, _, reflist = md.partition("\n# References")
    problems = []
    # in-text: "Author (2020)", "Author et al., 2020", "(Author & Other, 2020a; ...)"
    cites = set(re.findall(r"([A-Z][A-Za-zÀ-ž'\-]+)(?: et al\.| (?:&|and) [A-Z][A-Za-zÀ-ž'\-]+)?,? \(?(\d{4}[ab]?)\)?",
                           body))
    entries = re.findall(r"(?m)^(?:van )?([A-Z][A-Za-zÀ-ž'\-]+),.*?\((\d{4}[ab]?)[,)]", reflist)
    keys = {(a, y) for a, y in entries}
    # APA writes out co-authors when "et al." forms would collide ("Dang, Nguyen, & Vo, 2026"), so any
    # author surname of an entry also counts as a match for that entry's year
    coauthors = set()
    for m in re.finditer(r"(?m)^(?:van )?[A-Z].*?\((\d{4}[ab]?)[,)]", reflist):
        for name in re.findall(r"([A-Z][A-Za-zÀ-ž'\-]+), (?:[A-Z]\.)", m.group(0)):
            coauthors.add((name, m.group(1)))
    print(f"citation check: {len(cites)} author-year pairs in text, {len(keys)} reference entries")
    for a, y in sorted(cites):
        if (a, y) not in keys | coauthors and a not in {"Article", "Regulation", "Directive", "Decree", "Law", "Recital",
                                            "Annex", "Table", "Figure", "Section", "Amendment", "Rule"} | MONTHS:
            problems.append(f"in text, not in references: {a} {y}")
    for a, y in sorted(keys):
        if not re.search(rf"\b{re.escape(a)}\b[^()\n]{{0,60}}?\(?{y}", body):
            problems.append(f"in references, not cited: {a} {y}")
    return problems


def main() -> int:
    md = build()
    out = CH / f"{NAME}.md"
    out.write_text(md, encoding="utf-8")
    words = len(re.sub(r"(?s)\n# References.*", "", md).split())
    print(f"wrote {out.relative_to(ROOT)} ({words} words before the reference list)")
    for p in check_citations(md):
        print("CITATION CHECK:", p)
    if shutil.which("pandoc"):
        common = ["pandoc", str(out), "--resource-path", str(CH)]
        subprocess.run(common + ["-o", str(CH / f"{NAME}.docx")], check=True)
        print(f"wrote chapter/{NAME}.docx")
        if shutil.which("xelatex"):  # xelatex: the Vietnamese legal titles need Unicode fonts
            # the PDF uses the vector algorithm boxes; the DOCX keeps the PNG versions
            tex_md = CH / f".{NAME}.pdf.md"
            tex_md.write_text(re.sub(r"(figures/alg[^)]*)\.png", r"\1.pdf", md), encoding="utf-8")
            common = ["pandoc", str(tex_md), "--resource-path", str(CH)]
            subprocess.run(common + ["-o", str(CH / f"{NAME}.pdf"), "--pdf-engine=xelatex",
                                     "-V", "mainfont=Latin Modern Roman", "-V", "mathfont=Latin Modern Math",
                                     "-V", "geometry:margin=2.5cm", "-V", "fontsize=11pt",
                                     "-V", "colorlinks=true"], check=True)
            tex_md.unlink()
            print(f"wrote chapter/{NAME}.pdf")
    return 0


if __name__ == "__main__":
    sys.exit(main())
