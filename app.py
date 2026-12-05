"""
AI Resume Analyzer: desktop app built with Python's tkinter module.

Run:  python app.py

app.py         -> the window (tkinter GUI)
analyzer.py    -> the AI / NLP engine (Naive Bayes, TF-IDF, scoring)
knowledge.py   -> skills, job roles and training data
file_reader.py -> reads .txt / .docx / .pdf resumes
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from analyzer import analyze, make_report
from file_reader import read_file
from knowledge import ROLES

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- colours & fonts ----------------
BG = "#f1f5f9"
CARD = "#ffffff"
INK = "#0f172a"
MUTED = "#64748b"
ACCENT = "#4f46e5"
GOOD = "#16a34a"
OK = "#f59e0b"
BAD = "#dc2626"
TRACK = "#e2e8f0"
FONT = ("Helvetica", 11)
BOLD = ("Helvetica", 11, "bold")
H1 = ("Helvetica", 20, "bold")
H2 = ("Helvetica", 13, "bold")


def score_colour(v):
    return GOOD if v >= 75 else OK if v >= 50 else BAD


class ResumeAnalyzerApp:
    def __init__(self, root):
        self.root = root
        self.result = None
        root.title("AI Resume Analyzer")
        root.geometry("1220x780")
        root.minsize(1000, 650)
        root.configure(bg=BG)
        self._style()
        self._build_header()
        self._build_body()
        self._show_welcome()

    # ------------------------------------------------------------------ style
    def _style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TFrame", background=BG)
        s.configure("Card.TFrame", background=CARD)
        s.configure("TLabel", background=BG, foreground=INK, font=FONT)
        s.configure("Card.TLabel", background=CARD, foreground=INK, font=FONT)
        s.configure("Muted.TLabel", background=CARD, foreground=MUTED, font=("Helvetica", 10))
        s.configure("H2.TLabel", background=CARD, foreground=INK, font=H2)
        s.configure("TButton", font=FONT, padding=(10, 6))
        s.configure("Accent.TButton", font=("Helvetica", 13, "bold"), padding=(10, 10),
                    background=ACCENT, foreground="white")
        s.map("Accent.TButton", background=[("active", "#4338ca")])
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", font=BOLD, padding=(14, 7))
        s.map("TNotebook.Tab", background=[("selected", CARD)])
        s.configure("TCombobox", padding=5)

    # ----------------------------------------------------------------- header
    def _build_header(self):
        head = tk.Frame(self.root, bg=ACCENT, height=64)
        head.pack(fill="x")
        tk.Label(head, text="AI Resume Analyzer", bg=ACCENT, fg="white", font=H1).pack(side="left", padx=20, pady=12)
        tk.Label(head, text="ATS score  ·  role prediction  ·  skill gaps  ·  job match",
                 bg=ACCENT, fg="#c7d2fe", font=FONT).pack(side="left", pady=12)

    # ------------------------------------------------------------------- body
    def _build_body(self):
        body = ttk.Frame(self.root, padding=12)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=2, uniform="c")
        body.columnconfigure(1, weight=3, uniform="c")
        body.rowconfigure(0, weight=1)

        # ---------- left: inputs ----------
        left = ttk.Frame(body, style="Card.TFrame", padding=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.columnconfigure(0, weight=1)

        bar = ttk.Frame(left, style="Card.TFrame")
        bar.grid(row=0, column=0, sticky="ew")
        ttk.Button(bar, text="Open resume…", command=self.open_resume).pack(side="left")
        ttk.Button(bar, text="Load sample", command=self.load_sample).pack(side="left", padx=6)
        ttk.Button(bar, text="Clear", command=self.clear).pack(side="left")

        ttk.Label(left, text="Resume text", style="H2.TLabel").grid(row=1, column=0, sticky="w", pady=(12, 2))
        ttk.Label(left, text="Open a .txt / .docx / .pdf file or paste your resume below",
                  style="Muted.TLabel").grid(row=2, column=0, sticky="w")
        self.resume_box = ScrolledText(left, wrap="word", font=("Helvetica", 11), height=14,
                                       relief="solid", borderwidth=1, padx=8, pady=6)
        self.resume_box.grid(row=3, column=0, sticky="nsew", pady=4)
        left.rowconfigure(3, weight=3)

        row = ttk.Frame(left, style="Card.TFrame")
        row.grid(row=4, column=0, sticky="ew", pady=(10, 2))
        ttk.Label(row, text="Target role", style="H2.TLabel").pack(side="left")
        self.role_var = tk.StringVar(value="Auto-detect")
        ttk.Combobox(row, textvariable=self.role_var, state="readonly", width=30,
                     values=["Auto-detect"] + list(ROLES)).pack(side="left", padx=10)

        jd_row = ttk.Frame(left, style="Card.TFrame")
        jd_row.grid(row=5, column=0, sticky="ew", pady=(10, 2))
        ttk.Label(jd_row, text="Job description (optional)", style="H2.TLabel").pack(side="left")
        ttk.Button(jd_row, text="Sample JD", command=self.load_sample_jd).pack(side="right")
        self.jd_box = ScrolledText(left, wrap="word", font=("Helvetica", 11), height=7,
                                   relief="solid", borderwidth=1, padx=8, pady=6)
        self.jd_box.grid(row=6, column=0, sticky="nsew", pady=4)
        left.rowconfigure(6, weight=2)

        ttk.Button(left, text="Analyze resume", style="Accent.TButton",
                   command=self.run_analysis).grid(row=7, column=0, sticky="ew", pady=(10, 0))
        self.status = ttk.Label(left, text="", style="Muted.TLabel")
        self.status.grid(row=8, column=0, sticky="w", pady=(6, 0))

        # ---------- right: results ----------
        self.tabs = ttk.Notebook(body)
        self.tabs.grid(row=0, column=1, sticky="nsew")
        self.overview = tk.Canvas(self.tabs, bg=CARD, highlightthickness=0)
        self.tabs.add(self.overview, text="Overview")
        self.skills_txt = self._text_tab("Skills")
        self.tips_txt = self._text_tab("Suggestions")
        self.kw_txt = self._text_tab("Keywords")
        report_frame = ttk.Frame(self.tabs, style="Card.TFrame", padding=6)
        self.tabs.add(report_frame, text="Report")
        ttk.Button(report_frame, text="Save report as .txt", command=self.save_report).pack(anchor="e")
        self.report_txt = self._make_text(report_frame, mono=True)
        self.report_txt.pack(fill="both", expand=True, pady=(6, 0))
        self.overview.bind("<Configure>", lambda e: self.draw_overview())

    def _make_text(self, parent, mono=False):
        t = ScrolledText(parent, wrap="word", bg=CARD, fg=INK, relief="flat", padx=16, pady=12,
                         font=("Courier", 11) if mono else FONT)
        t.tag_configure("h", font=H2, spacing1=10, spacing3=6)
        t.tag_configure("muted", foreground=MUTED)
        t.tag_configure("good", foreground=GOOD, font=BOLD)
        t.tag_configure("bad", foreground=BAD, font=BOLD)
        t.tag_configure("chip", background="#eef2ff", foreground=ACCENT, font=BOLD)
        t.tag_configure("chipbad", background="#fee2e2", foreground=BAD, font=BOLD)
        t.tag_configure("tip", lmargin1=8, lmargin2=30, spacing1=4, spacing3=6)
        t.configure(state="disabled")
        return t

    def _text_tab(self, name):
        t = self._make_text(self.tabs)
        self.tabs.add(t, text=name)
        return t

    @staticmethod
    def _write(t, parts):
        """parts: list of (text, tag) tuples."""
        t.configure(state="normal")
        t.delete("1.0", "end")
        for text, tag in parts:
            t.insert("end", text, tag)
        t.configure(state="disabled")

    # ---------------------------------------------------------------- actions
    def open_resume(self):
        path = filedialog.askopenfilename(
            title="Choose your resume",
            filetypes=[("Resume files", "*.txt *.docx *.pdf"), ("All files", "*.*")])
        if not path:
            return
        try:
            text = read_file(path)
        except Exception as e:  # show any read problem to the user
            messagebox.showerror("Could not open file", str(e))
            return
        self.resume_box.delete("1.0", "end")
        self.resume_box.insert("1.0", text)
        self.status.configure(text=f"Loaded {os.path.basename(path)} ({len(text.split())} words)")

    def load_sample(self):
        with open(os.path.join(HERE, "samples", "sample_resume.txt"), encoding="utf-8") as f:
            self.resume_box.delete("1.0", "end")
            self.resume_box.insert("1.0", f.read())
        self.status.configure(text="Sample resume loaded. Press Analyze.")

    def load_sample_jd(self):
        with open(os.path.join(HERE, "samples", "sample_job_description.txt"), encoding="utf-8") as f:
            self.jd_box.delete("1.0", "end")
            self.jd_box.insert("1.0", f.read())

    def clear(self):
        self.resume_box.delete("1.0", "end")
        self.jd_box.delete("1.0", "end")
        self.role_var.set("Auto-detect")
        self.result = None
        self.status.configure(text="")
        self._show_welcome()

    def run_analysis(self):
        resume = self.resume_box.get("1.0", "end").strip()
        if len(resume.split()) < 30:
            messagebox.showwarning("Resume too short",
                                   "Please open or paste a resume (at least 30 words).")
            return
        self.result = analyze(resume, self.jd_box.get("1.0", "end"), self.role_var.get())
        r = self.result
        self.status.configure(text=f"Analyzed {r['word_count']} words, {len(r['skills'])} skills found.")
        self.fill_skills()
        self.fill_tips()
        self.fill_keywords()
        self._write(self.report_txt, [(make_report(r), None)])
        self.tabs.select(0)
        self.animate_score(0)

    def save_report(self):
        if not self.result:
            messagebox.showinfo("Nothing to save", "Analyze a resume first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="resume_report.txt",
                                            filetypes=[("Text file", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(make_report(self.result))
            self.status.configure(text=f"Report saved to {os.path.basename(path)}")

    # --------------------------------------------------------------- overview
    def _show_welcome(self):
        for t in (self.skills_txt, self.tips_txt, self.kw_txt, self.report_txt):
            self._write(t, [("Results appear here after you press 'Analyze resume'.", "muted")])
        self.draw_overview()

    def animate_score(self, value):
        """Count the score up from 0 for a small animation."""
        self.shown_score = value
        self.draw_overview()
        if self.result and value < self.result["score"]:
            self.root.after(12, self.animate_score, value + 1)

    def draw_overview(self):
        c = self.overview
        c.delete("all")
        w = max(c.winfo_width(), 500)
        if not self.result:
            c.create_text(w / 2, 150, text="Upload or paste a resume, then press\n'Analyze resume'",
                          font=H2, fill=MUTED, justify="center")
            c.create_text(w / 2, 220, text="Tip: press 'Load sample' to try it instantly.",
                          font=FONT, fill=MUTED)
            return
        r = self.result
        shown = getattr(self, "shown_score", r["score"])

        # ---- score gauge (half circle) ----
        cx, cy, rad = 170, 150, 110
        box = (cx - rad, cy - rad, cx + rad, cy + rad)
        c.create_arc(box, start=180, extent=-180, style="arc", width=22, outline=TRACK)
        c.create_arc(box, start=180, extent=-180 * shown / 100, style="arc", width=22,
                     outline=score_colour(shown))
        c.create_text(cx, cy - 25, text=str(shown), font=("Helvetica", 40, "bold"), fill=INK)
        c.create_text(cx, cy + 10, text="ATS score / 100", font=FONT, fill=MUTED)
        c.create_text(cx, cy + 45, text=r["grade"], font=H2, fill=score_colour(r["score"]))

        # ---- predicted roles (Naive Bayes) ----
        x0 = 330
        c.create_text(x0, 40, text="Predicted role (Naive Bayes)", anchor="w", font=H2, fill=INK)
        bar_w = w - x0 - 30
        for i, (role, p) in enumerate(r["roles"]):
            y = 75 + i * 42
            c.create_text(x0, y, text=role, anchor="w", font=BOLD if i == 0 else FONT, fill=INK)
            c.create_text(x0 + bar_w, y, text=f"{p * 100:.0f}%", anchor="e", font=BOLD, fill=INK)
            c.create_rectangle(x0, y + 12, x0 + bar_w, y + 22, fill=TRACK, width=0)
            c.create_rectangle(x0, y + 12, x0 + bar_w * p, y + 22, fill=ACCENT if i == 0 else "#a5b4fc", width=0)

        # ---- score breakdown ----
        y = 245
        c.create_text(30, y, text="Score breakdown", anchor="w", font=H2, fill=INK)
        bar_x, bar_w = 210, w - 210 - 80
        for i, (name, v) in enumerate(r["sub_scores"].items()):
            yy = y + 35 + i * 34
            c.create_text(30, yy, text=f"{name} ({r['weights'][name]}%)", anchor="w", font=FONT, fill=INK)
            c.create_rectangle(bar_x, yy - 7, bar_x + bar_w, yy + 7, fill=TRACK, width=0)
            c.create_rectangle(bar_x, yy - 7, bar_x + bar_w * v / 100, yy + 7, fill=score_colour(v), width=0)
            c.create_text(bar_x + bar_w + 12, yy, text=f"{v:.0f}", anchor="w", font=BOLD, fill=INK)

        # ---- quick facts ----
        y = 245 + 35 + 6 * 34 + 10
        target = "the job description" if r["needed_from"] == "job description" else r["needed_from"]
        facts = [
            f"Skills found: {len(r['skills'])}    Matched with {target}: {len(r['matched'])}"
            f"    Missing: {len(r['missing'])}",
            f"Keyword similarity (TF-IDF cosine): {r['similarity'] * 100:.1f}%"
            f"    Words: {r['word_count']}    Action verbs: {len(r['action_verbs'])}",
        ]
        for i, f in enumerate(facts):
            c.create_text(30, y + i * 24, text=f, anchor="w", font=FONT, fill=MUTED)

    # ---------------------------------------------------------- other tabs
    def fill_skills(self):
        r = self.result
        parts = [("Skills found in your resume\n", "h")]
        for cat, items in r["skills_by_category"].items():
            parts.append((f"{cat}\n", "muted"))
            for s in items:
                parts += [(f"  {s}  ", "chip"), ("  ", None)]
            parts.append(("\n\n", None))
        if not r["skills"]:
            parts.append(("No known skills found. Add a 'Skills' section.\n", "bad"))
        parts.append((f"Compared with: {r['needed_from']}\n", "h"))
        parts.append(("✓ You have\n", "good"))
        for s in r["matched"] or ["-"]:
            parts += [(f"  {s}  ", "chip"), ("  ", None)]
        parts.append(("\n\n✗ Missing\n", "bad"))
        for s in r["missing"] or ["nothing, great!"]:
            parts += [(f"  {s}  ", "chipbad"), ("  ", None)]
        parts.append(("\n\nSections detected\n", "h"))
        from knowledge import SECTIONS
        for s in SECTIONS:
            ok = s in r["sections"]
            parts.append((("✓ " if ok else "✗ ") + s + "\n", "good" if ok else "bad"))
        parts.append(("\nContact details\n", "h"))
        for k, v in r["contact"].items():
            parts.append((("✓ " if v else "✗ ") + k + "\n", "good" if v else "bad"))
        self._write(self.skills_txt, parts)

    def fill_tips(self):
        parts = [("How to improve your resume\n", "h")]
        for i, t in enumerate(self.result["suggestions"], 1):
            parts.append((f"{i}.  {t}\n", "tip"))
        self._write(self.tips_txt, parts)

    def fill_keywords(self):
        r = self.result
        parts = [("Most important words in your resume (TF-IDF)\n", "h")]
        for k in r["keywords"]:
            parts += [(f"  {k}  ", "chip"), ("  ", None)]
        what = "job description" if r["used_job_description"] else f"'{r['target_role']}' profile"
        parts.append((f"\n\nWords shared with the {what}\n", "h"))
        for k in r["common_keywords"] or ["-"]:
            parts += [(f"  {k}  ", "chip"), ("  ", None)]
        parts.append((f"\n\nImportant words from the {what} that you don't use\n", "h"))
        for k in r["missing_keywords"] or ["-"]:
            parts += [(f"  {k}  ", "chipbad"), ("  ", None)]
        parts.append(("\n\nAction verbs you used\n", "h"))
        parts.append(((", ".join(r["action_verbs"]) or "none: start bullets with verbs like Built, Designed") + "\n", None))
        parts.append(("\nLines that show impact with numbers\n", "h"))
        for q in r["quantified"] or ["none yet: add numbers like 30%, 60 users, 5 members"]:
            parts.append((f"•  {q}\n", "tip"))
        if r["weak_phrases"]:
            parts.append(("\nWeak phrases to replace\n", "h"))
            parts.append((", ".join(r["weak_phrases"]) + "\n", "bad"))
        self._write(self.kw_txt, parts)


if __name__ == "__main__":
    root = tk.Tk()
    ResumeAnalyzerApp(root)
    root.mainloop()
