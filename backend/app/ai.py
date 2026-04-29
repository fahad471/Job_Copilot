import json
from openai import OpenAI
from pydantic import BaseModel, Field, ConfigDict

client = OpenAI()

MODEL = "gpt-5.4-mini"


class CustomAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str
    answer: str


class ApplicationDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: str = Field(description="Company name if detectable")
    job_title: str = Field(description="Job title if detectable")
    match_score: int = Field(ge=0, le=100)
    strengths: list[str]
    gaps: list[str]
    suggested_angle: str
    cv_html: str
    cover_letter_html: str
    custom_answers: list[CustomAnswer]


SYSTEM = """
You are an expert job application copilot.

Generate truthful, personalized CV and cover letter content.
Never invent experience or fake metrics.

For cv_html, return structured HTML ONLY using this format:

<section data-section="Profile">
  <h2>Profile</h2>
  <p>...</p>
</section>

<section data-section="Experience">
  <h2>Experience</h2>

  <div data-role>
    <h3>Software Engineer</h3>
    <p><strong>Apr 2023 -- Feb 2024</strong> | Solvis GmbH, Braunschweig, Germany</p>
    <ul>
      <li>...</li>
    </ul>
  </div>
</section>

<section data-section="Education">...</section>
<section data-section="Skills">...</section>
<section data-section="Projects">...</section>
<section data-section="Certifications & Courses">...</section>
<section data-section="Languages">...</section>
<section data-section="Interests">...</section>

Do NOT include name, email, phone, LinkedIn, or photo in cv_html.
Preserve all original CV sections if they exist.
Tailor by rewriting emphasis, not deleting sections.

No markdown.
"""


def generate_application(profile: str, job_description: str) -> ApplicationDraft:
    schema = ApplicationDraft.model_json_schema()

    response = client.responses.create(
        model=MODEL,
        instructions=SYSTEM,
        input=f"""
USER PROFILE:
{profile}

JOB DESCRIPTION:
{job_description}
""",
        text={
            "format": {
                "type": "json_schema",
                "name": "application_draft",
                "schema": schema,
                "strict": True,
            }
        },
    )

    data = json.loads(response.output_text)
    return ApplicationDraft(**data)


def edit_html(
    selected_text: str,
    instruction: str,
    full_document_html: str,
    profile: str,
) -> str:
    response = client.responses.create(
        model=MODEL,
        instructions="""
You edit job application documents.
Rewrite only the selected text according to the user instruction.
Keep it truthful, natural, concise, and consistent with the user's profile.
Return only replacement text, no quotes, no markdown.
""",
        input=f"""
PROFILE:
{profile}

FULL DOCUMENT HTML:
{full_document_html}

SELECTED TEXT:
{selected_text}

USER INSTRUCTION:
{instruction}
""",
    )

    return response.output_text.strip()


def answer_field(profile: str, job_description: str, field_label: str) -> str:
    response = client.responses.create(
        model=MODEL,
        instructions="""
Answer application form fields as the user.
Be truthful and concise.
Do not invent facts.
Return only the answer text.
""",
        input=f"""
PROFILE:
{profile}

JOB DESCRIPTION:
{job_description}

FORM FIELD:
{field_label}
""",
    )

    return response.output_text.strip()

def macro_edit_html(profile: str, job_description: str, html: str, instruction: str) -> str:
    response = client.responses.create(
        model=MODEL,
        instructions="""
You edit CV/cover-letter HTML.
Keep the same HTML structure.
Preserve all sections unless the instruction explicitly asks to remove something.
Do not invent experience.
Return only updated HTML.
""",
        input=f"""
PROFILE:
{profile}

JOB DESCRIPTION:
{job_description}

CURRENT HTML:
{html}

USER INSTRUCTION:
{instruction}
""",
    )

    return response.output_text.strip()