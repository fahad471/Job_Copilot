function extractJobText() {
  const selectors = [
    '[class*=job]', '[id*=job]', '[class*=description]', '[id*=description]',
    'main', 'article', 'body'
  ];
  let best = '';
  for (const sel of selectors) {
    document.querySelectorAll(sel).forEach(el => {
      const text = (el.innerText || '').trim();
      if (text.length > best.length) best = text;
    });
  }
  return best.slice(0, 20000);
}

function findFields() {
  return Array.from(document.querySelectorAll('input, textarea, select')).map((el, index) => {
    const id = el.id;
    const name = el.getAttribute('name') || '';
    const aria = el.getAttribute('aria-label') || '';
    const placeholder = el.getAttribute('placeholder') || '';
    let label = '';
    if (id) {
      const lab = document.querySelector(`label[for="${CSS.escape(id)}"]`);
      if (lab) label = lab.innerText;
    }
    return { index, tag: el.tagName, type: el.getAttribute('type') || '', label, name, aria, placeholder };
  });
}

function fillField(index, value) {
  const fields = Array.from(document.querySelectorAll('input, textarea, select'));
  const el = fields[index];
  if (!el) return false;
  el.focus();
  el.value = value;
  el.dispatchEvent(new Event('input', { bubbles: true }));
  el.dispatchEvent(new Event('change', { bubbles: true }));
  return true;
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === 'EXTRACT_JOB') sendResponse({ text: extractJobText(), url: location.href, title: document.title });
  if (msg.type === 'FIND_FIELDS') sendResponse({ fields: findFields() });
  if (msg.type === 'FILL_FIELD') sendResponse({ ok: fillField(msg.index, msg.value) });
  return true;
});
