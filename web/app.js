// AI Resume Analyzer: web version.
// Loads Pyodide (Python in the browser), copies the project's own Python files
// into it, and calls analyzer.analyze() exactly like the Tkinter app does.

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const colour = (v) => (v >= 75 ? "#16a34a" : v >= 50 ? "#f59e0b" : "#dc2626");
let py = null;
let lastReport = "";

/* ---------- tabs ---------- */
document.querySelectorAll("nav button").forEach((b) => (b.onclick = () => {
  document.querySelectorAll("nav button").forEach((x) => x.classList.toggle("active", x === b));
  document.querySelectorAll(".tab").forEach((t) => (t.hidden = t.id !== b.dataset.tab));
  if (b.dataset.tab === "how") nbDemo();
}));

/* ---------- start Python ---------- */
(async function boot() {
  try {
    py = await loadPyodide();
    for (const f of ["knowledge.py", "analyzer.py", "file_reader.py"]) {
      py.FS.writeFile(f, await fetch(f).then((r) => { if (!r.ok) throw new Error(f + " not found"); return r.text(); }));
    }
    py.runPython(`
import json, sys
sys.path.insert(0, ".")
import analyzer, knowledge, file_reader

def run(resume, jd, role):
    r = analyzer.analyze(resume, jd, role)
    r["report"] = analyzer.make_report(r)
    r["skills"] = sorted(r["skills"])
    r["sections"] = sorted(r["sections"])
    r["all_sections"] = list(knowledge.SECTIONS)
    return json.dumps(r)

def roles():
    return json.dumps(list(knowledge.ROLES))

def predict_all(text):
    tokens = analyzer.tokenize(text)
    for s in analyzer.extract_skills(text):
        tokens += analyzer.tokenize(s) * 2
    return json.dumps(analyzer.ROLE_MODEL.predict_proba(tokens))

def read(path):
    return file_reader.read_file(path)
`);
    JSON.parse(py.globals.get("roles")()).forEach((r) => $("#role").insertAdjacentHTML("beforeend", `<option>${esc(r)}</option>`));
    $("#status").remove();
    $("#analyzeBtn").disabled = false;
  } catch (e) {
    $("#status").className = "status err";
    $("#status").textContent = "Could not start Python: " + e.message + ". Check your internet connection and reload.";
  }
})();

/* ---------- inputs ---------- */
$("#sampleBtn").onclick = async () => { $("#resume").value = await fetch("samples/sample_resume.txt").then((r) => r.text()); };
$("#jdBtn").onclick = async () => { $("#jd").value = await fetch("samples/sample_job_description.txt").then((r) => r.text()); };
$("#clearBtn").onclick = () => {
  $("#resume").value = ""; $("#jd").value = ""; $("#role").value = "Auto-detect"; $("#info").textContent = "";
  $("#results").innerHTML = `<div class="empty"><div class="big">📄</div><p>Load a resume and press <b>Analyze resume</b>.</p></div>`;
};
$("#fileIn").onchange = async (e) => {
  const f = e.target.files[0];
  if (!f || !py) return;
  try {
    const path = "/tmp/" + f.name.replace(/[^\w.]/g, "_");
    py.FS.writeFile(path, new Uint8Array(await f.arrayBuffer()));
    $("#resume").value = py.globals.get("read")(path);
    $("#info").textContent = `Loaded ${f.name} (${$("#resume").value.split(/\s+/).length} words)`;
  } catch (err) {
    alert(String(err.message || err).split("\n").filter(Boolean).pop());
  }
  e.target.value = "";
};

/* ---------- analyze ---------- */
$("#analyzeBtn").onclick = () => {
  const resume = $("#resume").value.trim();
  if (resume.split(/\s+/).length < 30) return alert("Please open or paste a resume (at least 30 words).");
  const r = JSON.parse(py.globals.get("run")(resume, $("#jd").value, $("#role").value));
  lastReport = r.report;
  $("#info").textContent = `Analyzed ${r.word_count} words · ${r.skills.length} skills found`;
  render(r);
  if (window.innerWidth < 900) $("#results").scrollIntoView({ behavior: "smooth" });
};

function gauge(score) {
  const R = 80, C = Math.PI * R;
  return `<svg viewBox="0 0 200 120" width="220">
    <path d="M20 100 A80 80 0 0 1 180 100" fill="none" stroke="#e2e8f0" stroke-width="18" stroke-linecap="round"/>
    <path id="gArc" d="M20 100 A80 80 0 0 1 180 100" fill="none" stroke="${colour(score)}" stroke-width="18"
          stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C}" style="transition:stroke-dashoffset 1s ease"/>
    <text x="100" y="88" text-anchor="middle" font-size="40" font-weight="800" fill="#0f172a" id="gNum">0</text>
    <text x="100" y="112" text-anchor="middle" font-size="11" fill="#64748b">ATS score / 100</text></svg>`;
}

const bar = (label, v, right, col) => `<div class="bar"><div class="lbl"><span>${label}</span><b>${right}</b></div>
  <div class="track"><div class="fill" data-w="${Math.max(0, Math.min(100, v))}" style="background:${col}"></div></div></div>`;
const chips = (list, cls = "") => `<div class="chips">${list.length ? list.map((s) => `<span class="chip ${cls}">${esc(s)}</span>`).join("") : '<span class="muted">none</span>'}</div>`;

function render(r) {
  const target = r.needed_from === "job description" ? "the job description" : r.needed_from;
  $("#results").innerHTML = `
  <div class="top-card"><div class="top">
    <div class="gauge">${gauge(r.score)}<div class="grade" style="color:${colour(r.score)}">${r.grade}</div></div>
    <div><h3>Predicted role (Naive Bayes)</h3>
      ${r.roles.map(([role, p], i) => bar(i ? role : `<b>${esc(role)}</b>`, p * 100, Math.round(p * 100) + "%", i ? "#a5b4fc" : "#4f46e5")).join("")}
      <p class="muted">Keyword similarity (TF-IDF cosine): <b>${(r.similarity * 100).toFixed(1)}%</b> · compared with ${esc(target)}</p>
    </div></div></div>

  <div><h3>Score breakdown</h3>
    ${Object.entries(r.sub_scores).map(([k, v]) => bar(`${k} <span class="muted">(${r.weights[k]}%)</span>`, v, Math.round(v), colour(v))).join("")}
  </div>

  <div class="two">
    <div><h3>Skills found</h3>
      ${Object.entries(r.skills_by_category).map(([c, s]) => `<div class="cat">${esc(c)}</div>${chips(s)}`).join("") || '<p class="muted">No known skills found.</p>'}
    </div>
    <div><h3>Compared with ${esc(target)}</h3>
      <div class="cat">✓ You have</div>${chips(r.matched, "ok")}
      <div class="cat">✗ Missing</div>${chips(r.missing, "bad")}
      <h3>Sections</h3><div class="checks">${r.all_sections.map((s) => `<span class="${r.sections.includes(s) ? "yes" : "no"}">${r.sections.includes(s) ? "✓" : "✗"} ${esc(s)}</span>`).join("")}</div>
      <h3>Contact</h3><div class="checks">${Object.entries(r.contact).map(([k, v]) => `<span class="${v ? "yes" : "no"}">${v ? "✓" : "✗"} ${k}</span>`).join("")}</div>
    </div>
  </div>

  <div><h3>💡 Suggestions</h3><ol class="tips">${r.suggestions.map((t) => `<li>${esc(t)}</li>`).join("")}</ol></div>

  <div class="two">
    <div><h3>Top keywords (TF-IDF)</h3>${chips(r.keywords)}
      <h3>Shared with ${r.used_job_description ? "the job description" : "the role profile"}</h3>${chips(r.common_keywords, "ok")}
      <h3>Missing keywords</h3>${chips(r.missing_keywords, "bad")}</div>
    <div><h3>Action verbs</h3>${chips(r.action_verbs)}
      <h3>Lines that show impact</h3>${r.quantified.length ? `<ol class="tips">${r.quantified.map((q) => `<li>${esc(q)}</li>`).join("")}</ol>` : '<p class="muted">none yet: add numbers like 30%, 60 users</p>'}
      ${r.weak_phrases.length ? `<h3>Weak phrases</h3>${chips(r.weak_phrases, "bad")}` : ""}</div>
  </div>

  <div><div class="row spread"><h3>Full report</h3><button class="ghost small" id="dlBtn">⬇ Download .txt</button></div>
    <pre class="report">${esc(r.report)}</pre></div>`;

  $("#dlBtn").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([lastReport], { type: "text/plain" }));
    a.download = "resume_report.txt";
    a.click();
  };
  // animations: bars grow, gauge sweeps, number counts up
  requestAnimationFrame(() => {
    document.querySelectorAll(".fill").forEach((f) => (f.style.width = f.dataset.w + "%"));
    const arc = $("#gArc"), C = Math.PI * 80;
    arc.style.strokeDashoffset = C * (1 - r.score / 100);
    const start = performance.now();
    const tick = () => {
      const t = Math.min(1, (performance.now() - start) / 900);
      $("#gNum").textContent = Math.round(r.score * t);
      if (t < 1) requestAnimationFrame(tick);
    };
    tick();
    setTimeout(() => ($("#gNum").textContent = r.score), 1000);   // always end on the exact score
  });
}

/* ---------- live Naive Bayes demo ---------- */
function nbDemo() {
  const run = () => {
    if (!py) return;
    const probs = JSON.parse(py.globals.get("predict_all")($("#nbIn").value));
    $("#nbOut").innerHTML = probs.map(([role, p], i) => bar(esc(role), p * 100, (p * 100).toFixed(1) + "%", i ? "#a5b4fc" : "#4f46e5")).join("");
    requestAnimationFrame(() => document.querySelectorAll("#nbOut .fill").forEach((f) => (f.style.width = f.dataset.w + "%")));
  };
  $("#nbIn").oninput = run;
  run();
}
