"""Typeset the algorithm boxes in scripts/algorithms/ to results/figures/ (vector PDF and 300 dpi PNG).

The PDF manuscript uses the vector version and the DOCX uses the PNG. Requires pdflatex (texlive-science
for algpseudocode) and pdftoppm.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "scripts" / "algorithms"
OUT = ROOT / "results" / "figures"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for tex in sorted(SRC.glob("alg*.tex")):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-output-directory", tmp,
                            tex.name], cwd=SRC, check=True, capture_output=True)
            pdf = Path(tmp) / f"{tex.stem}.pdf"
            shutil.copy(pdf, OUT / pdf.name)
            subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", str(pdf), str(OUT / tex.stem)],
                           check=True)
        print(f"wrote results/figures/{tex.stem}.pdf and .png")


if __name__ == "__main__":
    main()
