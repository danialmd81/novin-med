#!/usr/bin/env python3
"""Build main.pdf and a paste-ready main.txt from main.tex."""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent

with tempfile.TemporaryDirectory() as out:
    subprocess.run(
        [
            "xelatex",
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-output-directory={out}",
            "main.tex",
        ],
        cwd=here,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    shutil.copy(Path(out) / "main.pdf", here / "main.pdf")

source = (here / "main.tex").read_text(encoding="utf-8")
body = source.split(r"\begin{document}")[1].split(r"\end{document}")[0]
count = 1
while count:
    body, count = re.subn(r"\\(?:lr|textbf)\{([^{}]*)\}", r"\1", body)

sections = []
for chunk in re.split(r"\\section\*", body)[1:]:
    title, text = re.match(r"\{([^{}]*)\}(.*)", chunk, re.S).groups()
    text = re.sub(r"\\(?:subsection|subsubsection)\*\{([^{}]*)\}\s*", r"\1\n", text).strip()
    text = re.sub(r"\\(?:begin|end)\{itemize\}\n?", "", text)
    text = re.sub(r"[ \t]*\\item\s+", "- ", text).strip()
    leftover = re.search(r"[\\{}]", text)
    if leftover:
        raise SystemExit(f"Unconverted LaTeX in section: {title}")
    sections.append((title, text))

(here / "main.txt").write_text(
    "\n\n\n".join(f"### {title}\n\n{text}" for title, text in sections) + "\n",
    encoding="utf-8",
)

for title, text in sections:
    print(f"{len(text):5}  {title}")
