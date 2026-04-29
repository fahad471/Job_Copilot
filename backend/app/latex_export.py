import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString, Tag
SECTION_TITLES = [
    "profile",
    "experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "languages",
    "interests",
]

LATEX_SPECIALS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def latex_escape(text: str) -> str:
    return "".join(LATEX_SPECIALS.get(c, c) for c in text)


def html_node_to_latex(node) -> str:
    if isinstance(node, NavigableString):
        return latex_escape(str(node))

    if not isinstance(node, Tag):
        return ""

    name = node.name.lower()
    inner = "".join(html_node_to_latex(child) for child in node.children).strip()

    if name == "h1":
        return rf"{{\LARGE\textbf{{{inner}}}}}\\" + "\n"
    if name == "h2":
        return rf"\sectiontitle{{{inner}}}" + "\n"
    if name == "h3":
        return rf"\textbf{{{inner}}}\\" + "\n"
    if name == "p":
        return inner + "\n\n"
    if name == "strong":
        return rf"\textbf{{{inner}}}"
    if name == "ul":
        items = "".join(html_node_to_latex(child) for child in node.children)
        return "\\begin{itemize}\n" + items + "\\end{itemize}\n"
    if name == "li":
        return rf"\item {inner}" + "\n"
    if name == "br":
        return "\\\\\n"
    if name in ["section", "div"]:
        return "\n".join(html_node_to_latex(child) for child in node.children)

    return inner + "\n"


def html_to_latex_body(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    # Remove obvious duplicated CV header if AI produced one
    for tag in soup.find_all(["h1"]):
        tag.decompose()

    for p in soup.find_all("p"):
        text = p.get_text(" ", strip=True).lower()
        if "@" in text or "linkedin" in text or "phone" in text:
            p.decompose()

    return "\n".join(html_node_to_latex(child) for child in soup.contents)


CV_TEMPLATE = r"""
\documentclass[10.5pt,a4paper]{article}

\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}

\usepackage[a4paper,margin=1.45cm]{geometry}
\usepackage{parskip}
\usepackage{enumitem}
\setlist[itemize]{itemsep=1pt, topsep=2pt, leftmargin=1.2em}
\linespread{0.98}

\usepackage[hidelinks]{hyperref}
\usepackage{graphicx}

\hyphenpenalty=10000
\exhyphenpenalty=10000
\sloppy

\newcommand{\sectiontitle}[1]{%
  \vspace{4pt}%
  \textbf{\large #1}%
  \vspace{2pt}%
  \hrule%
  \vspace{4pt}%
}

\begin{document}

\begin{center}
\begin{minipage}[c]{0.72\textwidth}
  \centering
  {\LARGE\textbf{Fahad Zahid}}\\
  \vspace{4pt}
  {\large Software Engineer}\\
  \vspace{6pt}
  Email: \href{mailto:fzahid884@gmail.com}{fzahid884@gmail.com} \;|\;
  Phone: +49 157 38146108 \;|\;
  Munich, Germany\\
  LinkedIn: \href{https://linkedin.com/in/fahad-zahid-6612ba349}{linkedin.com/in/fahad-zahid-6612ba349}
\end{minipage}
\hfill
\begin{minipage}[c]{0.23\textwidth}
  \centering
  \includegraphics[width=3.2cm]{photo.png}
\end{minipage}
\end{center}

\vspace{4pt}

%__CV_BODY__

\end{document}
"""


async def latex_cv_to_pdf(cv_html: str, output_path: str):
    body = html_to_latex_body(cv_html)
    tex = CV_TEMPLATE.replace("%__CV_BODY__", body)

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    if shutil.which("pdflatex") is None:
        raise RuntimeError("pdflatex not found. Install MiKTeX and restart terminal.")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        assets_photo = Path(__file__).parent / "assets" / "photo.png"
        if assets_photo.exists():
            shutil.copy(assets_photo, tmp_path / "photo.png")

        tex_file = tmp_path / "cv.tex"
        tex_file.write_text(tex, encoding="utf-8")

        subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "cv.tex"],
            cwd=tmp_path,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        pdf_file = tmp_path / "cv.pdf"
        if not pdf_file.exists():
            raise RuntimeError("LaTeX did not produce PDF")

        shutil.copyfile(pdf_file, output)