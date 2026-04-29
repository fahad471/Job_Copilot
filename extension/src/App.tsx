import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = "http://localhost:8000";

type AppData = any;

function sendToTab(message: any): Promise<any> {
  return new Promise((resolve) => {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      const tabId = tabs[0]?.id;
      if (!tabId) return resolve(null);
      chrome.tabs.sendMessage(tabId, message, resolve);
    });
  });
}

function App() {
  const [cv, setCv] = useState("");
  const [profileSaved, setProfileSaved] = useState(false);
  const [jobText, setJobText] = useState("");
  const [appData, setAppData] = useState<AppData>(null);
  const [selected, setSelected] = useState("");
  const [instruction, setInstruction] = useState("");
  const [doc, setDoc] = useState<"cv" | "cover_letter">("cv");
  const [fields, setFields] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);

  const editorRef = useRef<HTMLDivElement | null>(null);

  const activeHtml = appData
    ? doc === "cv"
      ? appData.cv_html
      : appData.cover_letter_html
    : "";

  useEffect(() => {
    if (editorRef.current && appData) {
      editorRef.current.innerHTML = activeHtml || "";
    }
  }, [doc, appData?.id]);

  function syncEditorToState() {
    if (!appData || !editorRef.current) return "";

    const html = editorRef.current.innerHTML;

    setAppData({
      ...appData,
      [doc === "cv" ? "cv_html" : "cover_letter_html"]: html,
    });

    return html;
  }

  async function saveProfile() {
    await fetch(`${API}/profile`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ raw_cv: cv }),
    });
    setProfileSaved(true);
  }

  async function extractJob() {
    const res = await sendToTab({ type: "EXTRACT_JOB" });
    setJobText(res?.text || "");
  }

  async function generate() {
    setBusy(true);

    const tab = await sendToTab({ type: "EXTRACT_JOB" });

    const res = await fetch(`${API}/applications/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        job_description: jobText || tab?.text || "",
        job_url: tab?.url || "",
      }),
    });

    const data = await res.json();
    setAppData(data);
    setBusy(false);
  }

  async function editSelection() {
    if (!appData || !selected || !instruction) return;

    const html = syncEditorToState();

    setBusy(true);

    const res = await fetch(`${API}/applications/edit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        application_id: appData.id,
        document: doc,
        selected_text: selected,
        instruction,
        html,
      }),
    });

    const data = await res.json();

    setAppData({
      ...appData,
      [doc === "cv" ? "cv_html" : "cover_letter_html"]: data.html,
    });

    if (editorRef.current) {
      editorRef.current.innerHTML = data.html;
    }

    setInstruction("");
    setSelected("");
    setBusy(false);
  }

  async function macroEdit() {
    if (!appData || !instruction) return;

    const html = editorRef.current?.innerHTML || "";

    setBusy(true);

    const res = await fetch(`${API}/applications/macro-edit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        application_id: appData.id,
        document: doc,
        html,
        instruction,
      }),
    });

    const data = await res.json();

    setAppData({
      ...appData,
      [doc === "cv" ? "cv_html" : "cover_letter_html"]: data.html,
    });

    if (editorRef.current) {
      editorRef.current.innerHTML = data.html;
    }

    setInstruction("");
    setBusy(false);
  }

  async function saveDocument() {
    if (!appData) return;

    const html = editorRef.current?.innerHTML || "";

    await fetch(`${API}/applications/${appData.id}/document`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        document: doc,
        html,
      }),
    });

    setAppData({
      ...appData,
      [doc === "cv" ? "cv_html" : "cover_letter_html"]: html,
    });
  }

  async function detectFields() {
    const res = await sendToTab({ type: "FIND_FIELDS" });
    setFields(res?.fields || []);
  }

  async function fillWithAI(field: any) {
    const label =
      field.label ||
      field.aria ||
      field.placeholder ||
      field.name ||
      `Field ${field.index}`;

    const res = await fetch(`${API}/applications/field-answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ application_id: appData.id, field_label: label }),
    });

    const data = await res.json();

    await sendToTab({
      type: "FILL_FIELD",
      index: field.index,
      value: data.answer,
    });
  }

  return (
    <div className="panel">
      <h1>Job Copilot</h1>

      <section>
        <h2>1. Profile</h2>
        <textarea
          placeholder="Paste your CV text here for MVP"
          value={cv}
          onChange={(e) => setCv(e.target.value)}
        />
        <button onClick={saveProfile}>Save profile</button>
        {profileSaved && <span> saved</span>}
      </section>

      <section>
        <h2>2. Job page</h2>
        <button onClick={extractJob}>Extract current job</button>
        <textarea
          value={jobText}
          onChange={(e) => setJobText(e.target.value)}
          placeholder="Job description appears here"
        />
        <button disabled={busy} onClick={generate}>
          {busy ? "Working..." : "Generate application"}
        </button>
      </section>

      {appData && (
        <section>
          <h2>3. Review</h2>

          <p>
            <b>{appData.job_title}</b> at <b>{appData.company}</b> — Match{" "}
            {appData.match_score}%
          </p>

          <p>{appData.suggested_angle}</p>

          <div className="tabs">
            <button onClick={() => setDoc("cv")}>CV</button>
            <button onClick={() => setDoc("cover_letter")}>Cover Letter</button>
            <button onClick={saveDocument}>Save manual edits</button>
          </div>

          <div
            ref={editorRef}
            className="preview"
            contentEditable
            suppressContentEditableWarning
            onBlur={syncEditorToState}
            onMouseUp={() =>
              setSelected(window.getSelection()?.toString() || "")
            }
          />

          <input
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
            placeholder="Selected text"
          />

          <input
            value={instruction}
            onChange={(e) => setInstruction(e.target.value)}
            placeholder="e.g. make this stronger"
          />

          <button disabled={busy} onClick={editSelection}>
            Apply AI edit
          </button>

          <button disabled={busy} onClick={macroEdit}>
            Apply to whole document
          </button>

          <p>
            <a
              target="_blank"
              href={`${API}/applications/${appData.id}/pdf/${
                doc === "cv" ? "cv" : "cover_letter"
              }`}
            >
              Export {doc} PDF
            </a>
          </p>
        </section>
      )}

      {appData && (
        <section>
          <h2>4. Autofill</h2>
          <button onClick={detectFields}>Detect form fields</button>

          {fields.map((f) => (
            <div className="field" key={f.index}>
              <span>
                {f.label ||
                  f.aria ||
                  f.placeholder ||
                  f.name ||
                  `${f.tag} ${f.index}`}
              </span>
              <button onClick={() => fillWithAI(f)}>Fill with AI</button>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
