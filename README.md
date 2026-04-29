# Job Application Copilot Starter

MVP: Chrome side panel + FastAPI backend + OpenAI + PDF export + basic autofill.

## 1. Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and add OPENAI_API_KEY
playwright install chromium
uvicorn app.main:app --reload --port 8000
```

Open API docs: http://localhost:8000/docs

## 2. Extension setup

```bash
cd extension
npm install
npm run build
```

Then Chrome:

1. Open `chrome://extensions`
2. Enable Developer Mode
3. Click Load unpacked
4. Select `extension/dist` after build
5. Click the extension icon to open the side panel

## 3. First test

1. Open any job post page.
2. Open side panel.
3. Paste your CV into Profile and save.
4. Click Extract current job.
5. Click Generate application.
6. Select text in the preview and ask for an edit.
7. Export PDF.
8. On an application form, click Detect form fields and Fill with AI.

## Important MVP limits

- No authentication yet.
- SQLite local database only.
- Basic job extraction using page text.
- Autofill is basic and requires review.
- Never auto-submit applications.
