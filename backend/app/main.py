from dotenv import load_dotenv
load_dotenv()

import json

import fitz  # PyMuPDF
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlmodel import Session, select

from .db import init_db, get_session
from .models import UserProfile, Application
from .ai import generate_application, edit_html, answer_field, macro_edit_html
from .pdf import html_to_pdf
from .latex_export import latex_cv_to_pdf


app = FastAPI(title="Job Application Copilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


class ProfileIn(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    raw_cv: str
    portfolio: str = ""
    preferences: str = ""
    writing_style: str = "Professional, direct, natural, non-generic."


class GenerateIn(BaseModel):
    job_description: str
    job_url: str = ""


class EditIn(BaseModel):
    application_id: int
    document: str
    selected_text: str
    instruction: str


class FieldAnswerIn(BaseModel):
    application_id: int
    field_label: str


class UpdateDocumentRequest(BaseModel):
    document: str
    html: str


class MacroEditRequest(BaseModel):
    application_id: int
    document: str
    html: str
    instruction: str


@app.post("/profile")
def save_profile(data: ProfileIn, session: Session = Depends(get_session)):
    existing = session.exec(select(UserProfile)).first()
    profile = existing or UserProfile()

    for k, v in data.model_dump().items():
        setattr(profile, k, v)

    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile


@app.get("/profile")
def get_profile(session: Session = Depends(get_session)):
    profile = session.exec(select(UserProfile)).first()

    if not profile:
        raise HTTPException(404, "No profile yet")

    return profile


def profile_text(profile: UserProfile) -> str:
    if not profile:
        return ""

    return f"""
Name: {profile.full_name}
Email: {profile.email}
Phone: {profile.phone}
Location: {profile.location}
CV: {profile.raw_cv}
Portfolio: {profile.portfolio}
Preferences: {profile.preferences}
Writing style: {profile.writing_style}
"""


@app.post("/applications/generate")
def create_application(data: GenerateIn, session: Session = Depends(get_session)):
    profile = session.exec(select(UserProfile)).first()

    if not profile:
        raise HTTPException(400, "Create a profile first")

    draft = generate_application(profile_text(profile), data.job_description)

    app_row = Application(
        company=draft.company or "Unknown company",
        job_title=draft.job_title or "Unknown role",
        job_url=data.job_url,
        job_description=data.job_description,
        match_score=draft.match_score,
        cv_html=draft.cv_html,
        cover_letter_html=draft.cover_letter_html,
        custom_answers_json=json.dumps(
            [answer.model_dump() for answer in draft.custom_answers]
        ),
    )

    session.add(app_row)
    session.commit()
    session.refresh(app_row)

    return {
        **app_row.model_dump(),
        "strengths": draft.strengths,
        "gaps": draft.gaps,
        "suggested_angle": draft.suggested_angle,
        "custom_answers": [answer.model_dump() for answer in draft.custom_answers],
    }


@app.put("/applications/{application_id}/document")
def update_document(
    application_id: int,
    data: UpdateDocumentRequest,
    session: Session = Depends(get_session),
):
    app_row = session.get(Application, application_id)

    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found")

    if data.document == "cv":
        app_row.cv_html = data.html
    elif data.document == "cover_letter":
        app_row.cover_letter_html = data.html
    else:
        raise HTTPException(status_code=400, detail="Invalid document")

    session.add(app_row)
    session.commit()
    session.refresh(app_row)

    return {"ok": True}


@app.post("/applications/edit")
def edit_application(data: EditIn, session: Session = Depends(get_session)):
    profile = session.exec(select(UserProfile)).first()
    app_row = session.get(Application, data.application_id)

    if not profile or not app_row:
        raise HTTPException(404, "Profile or application not found")

    if data.document == "cv":
        html = app_row.cv_html
    elif data.document == "cover_letter":
        html = app_row.cover_letter_html
    else:
        raise HTTPException(400, "Invalid document")

    replacement = edit_html(
        data.selected_text,
        data.instruction,
        html,
        profile_text(profile),
    )

    new_html = html.replace(data.selected_text, replacement, 1)

    if data.document == "cv":
        app_row.cv_html = new_html
    else:
        app_row.cover_letter_html = new_html

    session.add(app_row)
    session.commit()
    session.refresh(app_row)

    return {"replacement": replacement, "html": new_html}


@app.post("/applications/macro-edit")
def macro_edit(data: MacroEditRequest, session: Session = Depends(get_session)):
    profile = session.exec(select(UserProfile)).first()
    app_row = session.get(Application, data.application_id)

    if not profile or not app_row:
        raise HTTPException(404, "Profile or application not found")

    if data.document not in ["cv", "cover_letter"]:
        raise HTTPException(400, "Invalid document")

    updated = macro_edit_html(
        profile_text(profile),
        app_row.job_description,
        data.html,
        data.instruction,
    )

    if data.document == "cv":
        app_row.cv_html = updated
    else:
        app_row.cover_letter_html = updated

    session.add(app_row)
    session.commit()
    session.refresh(app_row)

    return {"html": updated}


@app.post("/applications/field-answer")
def make_field_answer(data: FieldAnswerIn, session: Session = Depends(get_session)):
    profile = session.exec(select(UserProfile)).first()
    app_row = session.get(Application, data.application_id)

    if not profile or not app_row:
        raise HTTPException(404, "Profile or application not found")

    answer = answer_field(profile_text(profile), app_row.job_description, data.field_label)

    try:
        answers = json.loads(app_row.custom_answers_json or "[]")
    except json.JSONDecodeError:
        answers = []

    answers.append({"question": data.field_label, "answer": answer})
    app_row.custom_answers_json = json.dumps(answers)

    session.add(app_row)
    session.commit()
    session.refresh(app_row)

    return {"answer": answer}


@app.get("/applications")
def list_applications(session: Session = Depends(get_session)):
    return session.exec(select(Application).order_by(Application.created_at.desc())).all()


@app.get("/applications/{application_id}/pdf/{document}")
async def export_pdf(
    application_id: int,
    document: str,
    session: Session = Depends(get_session),
):
    app_row = session.get(Application, application_id)

    if not app_row:
        raise HTTPException(404, "Application not found")

    if document == "cv":
        content = app_row.cv_html
    elif document == "cover_letter":
        content = app_row.cover_letter_html
    else:
        raise HTTPException(400, "Invalid document")

    safe_name = f"{application_id}_{document}.pdf"
    path = f"./generated/{safe_name}"

    if document == "cv":
        await latex_cv_to_pdf(content, path)
    else:
        await html_to_pdf(content, path)

    return FileResponse(path, media_type="application/pdf", filename=safe_name)


@app.post("/upload-cv-pdf")
async def upload_cv_pdf(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        return {"error": "Please upload a PDF"}

    pdf_bytes = await file.read()
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    text_parts = []
    for page in doc:
        text_parts.append(page.get_text())

    extracted_text = "\n".join(text_parts).strip()

    return {
        "filename": file.filename,
        "text": extracted_text,
    }