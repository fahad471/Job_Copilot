import shutil
import subprocess
import tempfile
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
USER_FILES = BASE_DIR / "user_files"

CV_TEX = USER_FILES / "cv.tex"
PHOTO = USER_FILES / "photo.png"


def compile_latex_to_pdf(tex_content: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        tex_file = tmp_path / "cv.tex"
        tex_file.write_text(tex_content, encoding="utf-8")

        if PHOTO.exists():
            shutil.copy(PHOTO, tmp_path / "photo.png")

        result = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "cv.tex"],
            cwd=tmp_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        if result.returncode != 0:
            raise RuntimeError(result.stdout + "\n" + result.stderr)

        pdf_file = tmp_path / "cv.pdf"
        shutil.copyfile(pdf_file, output_path)


def read_cv_tex() -> str:
    return CV_TEX.read_text(encoding="utf-8")


def save_cv_tex(content: str) -> None:
    USER_FILES.mkdir(parents=True, exist_ok=True)
    CV_TEX.write_text(content, encoding="utf-8")