from pathlib import Path
from xhtml2pdf import pisa


PDF_CSS = """
<style>
  @page {
    size: A4;
    margin: 18mm 16mm 18mm 16mm;
  }

  body {
    font-family: Arial, sans-serif;
    font-size: 12px;
    line-height: 1.45;
    color: #111;
  }

  h1 {
    font-size: 24px;
    margin-bottom: 6px;
  }

  h2 {
    font-size: 16px;
    margin-top: 18px;
    border-bottom: 1px solid #ddd;
    padding-bottom: 4px;
  }

  h3 {
    font-size: 13px;
    margin-bottom: 4px;
  }

  p {
    margin: 6px 0;
  }

  ul {
    margin-top: 6px;
    padding-left: 18px;
  }

  li {
    margin-bottom: 4px;
  }
</style>
"""


async def html_to_pdf(html: str, output_path: str):
    full_html = f"""
    <!doctype html>
    <html>
      <head>
        <meta charset="utf-8" />
        {PDF_CSS}
      </head>
      <body>
        {html}
      </body>
    </html>
    """

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "wb") as f:
        result = pisa.CreatePDF(full_html, dest=f)

    if result.err:
        raise RuntimeError("PDF generation failed")