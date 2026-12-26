import React, { useCallback, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api.js";

const CLASSES = ["Human-written", "AI-generated", "AI + humanizer"];
const LANGS = { en: "English", ru: "Русский", kk: "Қазақша" };
const OK = new Set(["Verified", "OK", "Reachable"]);
const WARN = new Set(["Not verified", "Partly matching", "Redirect", "Not checked", "Warning"]);
const ANALYSIS_TEXT = {
  pending: "Analysis is running…",
  done: "Done",
  model_not_configured: "No detector model on the server",
  too_short: "Too little prose for an estimate",
  failed: "Failed",
};

function Pill({ status }) {
  const cls = OK.has(status) ? "g" : WARN.has(status) ? "y" : "r";
  return <span className={`pill ${cls}`}>{status}</span>;
}

function Headline({ p }) {
  if (!p.probs) return null;
  const ai = p.probs[1] + p.probs[2];
  return (
    <div className="headline">
      <div className={`big ${ai >= 50 ? "hot" : ""}`}>
        <span>{ai}%</span>AI-written text
        <small>{p.probs[2]}% of it looks humanized</small>
      </div>
      <div className="big human">
        <span>{p.probs[0]}%</span>Human-written text
      </div>
    </div>
  );
}

function Probs({ probs }) {
  if (!probs) return null;
  return (
    <div>
      {CLASSES.map((c, i) => (
        <div className="pr" key={c}>
          {c}: <b>{probs[i]}%</b>
          <div>
            <i style={{ width: `${probs[i]}%` }} className={`b${i}`} />
          </div>
        </div>
      ))}
    </div>
  );
}

function issues(p) {
  return ["refs", "links"].reduce(
    (n, k) => n + (p[k] || []).filter((r) => !OK.has(r[1]) && r[1] !== "Not checked").length,
    0
  );
}

// ---------------- sign in ----------------
function Login({ onDone }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [meta, setMeta] = useState(null);
  useEffect(() => {
    api.meta().then(setMeta).catch(() => {});
  }, []);

  async function submit(e) {
    e.preventDefault();
    setErr("");
    setBusy(true);
    try {
      if (mode === "register") await api.register(email, name, password);
      await api.login(email, password);
      onDone();
    } catch (x) {
      setErr(x.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login card">
      <h2>{mode === "login" ? "Sign in" : "Create a student account"}</h2>
      <form onSubmit={submit}>
        <label>E-mail</label>
        <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        {mode === "register" && (
          <>
            <label>Full name</label>
            <input required value={name} onChange={(e) => setName(e.target.value)} />
          </>
        )}
        <label>Password</label>
        <input type="password" required minLength={8} value={password}
               onChange={(e) => setPassword(e.target.value)} />
        {err && <p className="err">{err}</p>}
        <p>
          <button className="pri" disabled={busy}>{mode === "login" ? "Sign in" : "Register"}</button>{" "}
          <button type="button" className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
            {mode === "login" ? "Student? Create an account" : "I already have an account"}
          </button>
        </p>
      </form>
      <p className="note">Instructor accounts are created by the administrator.</p>
      {meta?.demo_login && (
        <div className="demo">
          <b>Demo mode.</b> Teacher: {meta.demo_login.email} / {meta.demo_login.password}<br />
          Student: {meta.demo_login.student_email} / {meta.demo_login.password}{" "}
          <button type="button" onClick={() => { setMode("login"); setEmail(meta.demo_login.email); setPassword(meta.demo_login.password); }}>
            Fill in teacher login
          </button>
        </div>
      )}
      {meta && !meta.detector && <p className="err">No detector model is loaded on this server.</p>}
    </div>
  );
}

// ---------------- instructor: upload ----------------
function Upload({ students, onUploaded }) {
  const [file, setFile] = useState(null);
  const [studentId, setStudentId] = useState("");
  useEffect(() => {
    if (!studentId && students.length) setStudentId(String(students[0].id));
  }, [students, studentId]);
  const [result, setResult] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const isZip = file && file.name.toLowerCase().endsWith(".zip");

  async function submit(e) {
    e.preventDefault();
    setErr("");
    setResult(null);
    setBusy(true);
    try {
      const r = await api.upload(file, isZip ? null : studentId);
      setResult(r);
      onUploaded();
    } catch (x) {
      setErr(x.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card">
      <h3>Upload a student report</h3>
      <form onSubmit={submit}>
        <label>File: DOCX, PDF or TXT in English, Russian or Kazakh (or a ZIP batch with files named after students)</label>
        <input type="file" accept=".docx,.pdf,.txt,.zip" required onChange={(e) => setFile(e.target.files[0] || null)} />
        {!isZip && (
          <>
            <label>Student</label>
            <select required value={studentId} onChange={(e) => setStudentId(e.target.value)}>
              <option value="">Choose a student…</option>
              {students.map((s) => (
                <option key={s.id} value={s.id}>{s.full_name} ({s.email})</option>
              ))}
            </select>
          </>
        )}
        <p><button className="pri" disabled={busy || !file}>{busy ? "Uploading…" : "Upload and analyse"}</button></p>
      </form>
      {err && <p className="err">{err}</p>}
      {result && (
        <table>
          <thead><tr><th>File</th><th>Status</th><th>Details</th></tr></thead>
          <tbody>
            {result.results.map((r, i) => (
              <tr key={i}>
                <td>{r.file}</td>
                <td><Pill status={r.status === "accepted" ? "OK" : r.status} /></td>
                <td>{r.error || `language: ${r.language}${r.warnings?.length ? "; " + r.warnings.join("; ") : ""}`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="note">The AI-text estimate and the reference checks run in the background; open the report in the list below.</p>
    </div>
  );
}

// ---------------- report list ----------------
function ReportList({ reports, names, onOpen, staff }) {
  const text = reports.filter((r) => r.kind === "text");
  if (!text.length) return <p className="note">No reports yet.</p>;
  return (
    <table>
      <thead>
        <tr>
          {staff && <th>Student</th>}<th>File</th><th>Language</th><th>AI-text estimate (human / AI / AI+hum.)</th>
          <th>Issues in references and links</th><th>Status</th><th />
        </tr>
      </thead>
      <tbody>
        {text.slice().reverse().map((r) => {
          const p = r.payload || {};
          return (
            <tr key={r.id}>
              {staff && <td>{names[r.student_id] || r.student_id}</td>}
              <td>{p.file}</td>
              <td>{LANGS[p.lang] || p.lang}</td>
              <td>{p.probs ? <><b>AI {p.probs[1] + p.probs[2]}%</b> · human {p.probs[0]}% <span className="note">({p.probs.map((x) => `${x}%`).join(" / ")})</span></> : ANALYSIS_TEXT[p.analysis] || p.analysis}</td>
              <td>{p.refs || p.links ? issues(p) : "–"}</td>
              <td><span className={`pill ${r.status === "released" ? "g" : ""}`}>{r.status === "released" ? "Released" : "Draft, not visible to student"}</span></td>
              <td><button onClick={() => onOpen(r.id)}>Open</button></td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

// ---------------- report detail ----------------
function CheckTable({ title, rows }) {
  if (!rows?.length) return null;
  return (
    <>
      <h4>{title}</h4>
      <table>
        <thead><tr><th>Item</th><th>Status</th><th>Evidence</th></tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}><td className="item">{r[0]}</td><td><Pill status={r[1]} /></td><td>{r[2]}</td></tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

function ReportView({ id, staff, name, onBack, onChanged }) {
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [contest, setContest] = useState("");

  const [contests, setContests] = useState([]);
  const [decision, setDecision] = useState("");
  const load = useCallback(async () => {
    try {
      setR(await api.report(id));
      setContests(await api.contests(id));
    } catch (x) {
      setErr(x.message);
    }
  }, [id]);
  useEffect(() => {
    load();
  }, [load]);
  // background analysis: refresh while it is pending
  useEffect(() => {
    if (r?.payload?.analysis !== "pending" && r?.payload?.checks !== "pending") return;
    const t = setTimeout(load, 3000);
    return () => clearTimeout(t);
  }, [r, load]);

  async function act(fn, done) {
    setErr("");
    setMsg("");
    try {
      await fn();
      setMsg(done);
      await load();
      onChanged();
    } catch (x) {
      setErr(x.message);
    }
  }

  if (!r) return <p>{err || "Loading…"}</p>;
  const p = r.payload || {};
  return (
    <div>
      <p><button onClick={onBack}>← All reports</button></p>
      <h2>
        {name ? `${name} — ` : ""}{p.file} <small>({LANGS[p.lang] || p.lang}) · {r.status === "released" ? "released" : "draft"}</small>
      </h2>
      <div className="grid">
        <div>
          <div className="card">
            <h3>A. AI-text analysis</h3>
            {p.analysis !== "done" && <p>{ANALYSIS_TEXT[p.analysis] || p.analysis}. {p.analysis_note}</p>}
            {p.analysis === "done" && !p.fragments?.length && (
              <p>No segment reached the flag threshold ({Math.round((p.flag_threshold || 0.5) * 100)}% AI).</p>
            )}
            {(p.fragments || []).map((f, i) => (
              <div key={i} className={`frag l${f[1]}`}>
                <div className="fraghead"><Pill status={CLASSES[f[1] - 1]} /> <span className="note">{f[2]}</span></div>
                <div className="fragtext">{f[0]}</div>
              </div>
            ))}
            {p.segments?.length > 0 && (
              <>
                <h4>All segments</h4>
                <div className="segbar">
                  {p.segments.map((s, i) => {
                    const ai = s.probs[1] + s.probs[2];
                    return (
                      <span key={i} title={`Segment ${i + 1}: ${s.words} words, AI ${Math.round(ai * 100)}%`}
                            style={{ flex: s.words, opacity: 0.25 + 0.75 * ai }}
                            className={ai >= (p.flag_threshold || 0.5) ? "hot" : ""} />
                    );
                  })}
                </div>
                <p className="note">Each block is one part of the report, darker = higher AI probability.</p>
              </>
            )}
          </div>
          <div className="card">
            <h3>B. References and links</h3>
            {p.checks === "pending" && <p className="note">Checking references and links…</p>}
            {!p.refs && !p.links && p.checks !== "pending" && <p className="note">Not checked yet.</p>}
            <CheckTable title="References" rows={p.refs} />
            <CheckTable title="Links and DOIs" rows={p.links} />
          </div>
        </div>
        <div>
          <div className="card">
            <h3>Estimate for the whole report</h3>
            <Headline p={p} />
            <Probs probs={p.probs} />
            <p className="note">{p.analysis_note || "An estimate, not proof. The instructor decides."}</p>
          </div>
          <div className="card actions">
            <button onClick={() => act(() => api.downloadPdf(r.id), "")}>Download PDF</button>
            {staff && r.status === "draft" && (
              <>
                <button onClick={() => act(() => api.analyze(r.submission_id), "Analysis repeated")}>Run analysis again</button>
                <button className="pri" onClick={() => act(() => api.release(r.id), "Released to the student")}>
                  Release to student
                </button>
              </>
            )}
            {msg && <p className="ok">{msg}</p>}
            {err && <p className="err">{err}</p>}
          </div>
          {contests.length > 0 && (
            <div className="card">
              <h3>Review requests</h3>
              {contests.map((c) => (
                <div key={c.id} className="contest">
                  <p>“{c.message}”</p>
                  <p>
                    <span className={`pill ${c.status === "upheld" ? "g" : c.status === "rejected" ? "r" : "y"}`}>
                      {c.status === "open" ? "waiting for the instructor" : c.status}
                    </span>{" "}
                    {c.decision && <span>{c.decision}</span>}
                  </p>
                  {staff && c.status === "open" && (
                    <>
                      <textarea rows={2} value={decision} placeholder="Decision and reason (the student will see it)"
                                onChange={(e) => setDecision(e.target.value)} />
                      <p>
                        <button disabled={decision.trim().length < 3}
                                onClick={() => act(() => api.decide(c.id, "upheld", decision), "Request upheld")}>Uphold</button>{" "}
                        <button disabled={decision.trim().length < 3}
                                onClick={() => act(() => api.decide(c.id, "rejected", decision), "Request rejected")}>Reject</button>
                      </p>
                    </>
                  )}
                </div>
              ))}
            </div>
          )}
          {!staff && (
            <div className="card">
              <h3>Disagree with this report?</h3>
              <textarea rows={4} value={contest} placeholder="Explain why, e.g. link to your drafts or version history"
                        onChange={(e) => setContest(e.target.value)} />
              <p>
                <button disabled={contest.trim().length < 10}
                        onClick={() => act(() => api.contest(r.id, contest), "Your request was sent to the instructor")}>
                  Request a review
                </button>
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ---------------- student: consent ----------------
function Consent() {
  const [info, setInfo] = useState(null);
  const [active, setActive] = useState(null);
  const [chosen, setChosen] = useState({ text_analysis: true });
  const [err, setErr] = useState("");

  const load = useCallback(async () => {
    const [pur, cons] = await Promise.all([api.purposes(), api.consents()]);
    setInfo(pur);
    setActive(cons.find((c) => !c.withdrawn_at && c.version === pur.version) || null);
  }, []);
  useEffect(() => {
    load().catch((x) => setErr(x.message));
  }, [load]);

  if (!info) return null;
  if (active) return <p className="note">Consent given for: {active.purposes.join(", ")} (version {active.version}).</p>;
  return (
    <div className="card">
      <h3>Consent to processing of personal data</h3>
      <p className="note">Your instructor can analyse your report only with your consent (Law of RK No. 94-V).</p>
      {Object.entries(info.purposes).map(([k, v]) => (
        <label key={k} className="check">
          <input type="checkbox" checked={!!chosen[k]} onChange={(e) => setChosen({ ...chosen, [k]: e.target.checked })} /> {v}
        </label>
      ))}
      <p>
        <button className="pri" onClick={() =>
          api.giveConsent(info.version, Object.keys(chosen).filter((k) => chosen[k])).then(load).catch((x) => setErr(x.message))}>
          Give consent
        </button>
      </p>
      {err && <p className="err">{err}</p>}
    </div>
  );
}

// ---------------- app ----------------
export default function App() {
  const [me, setMe] = useState(null);
  const [ready, setReady] = useState(false);
  const [users, setUsers] = useState([]);
  const [reports, setReports] = useState([]);
  const [open, setOpen] = useState(null);
  const [err, setErr] = useState("");
  const staff = me && me.role !== "student";

  const loadMe = useCallback(async () => {
    if (!getToken()) return setReady(true);
    try {
      setMe(await api.me());
    } catch {
      setToken(null);
    }
    setReady(true);
  }, []);
  const refresh = useCallback(async () => {
    if (!me) return;
    try {
      setReports(await api.reports());
      if (me.role !== "student") setUsers(await api.users());
    } catch (x) {
      setErr(x.message);
    }
  }, [me]);

  useEffect(() => {
    loadMe();
  }, [loadMe]);
  useEffect(() => {
    refresh();
  }, [refresh]);
  // reports analysed in the background: refresh the list until none is pending
  useEffect(() => {
    if (open || !reports.some((r) => r.payload?.analysis === "pending" || r.payload?.checks === "pending")) return;
    const t = setTimeout(refresh, 3000);
    return () => clearTimeout(t);
  }, [reports, open, refresh]);

  if (!ready) return null;
  const names = Object.fromEntries(users.map((u) => [u.id, u.full_name]));
  return (
    <>
      <header>
        <div className="logo">Academic Integrity Platform <small>decision support for instructors</small></div>
        {me && (
          <div className="who">
            {me.full_name} · {me.role}{" "}
            <button onClick={() => { setToken(null); setMe(null); setOpen(null); }}>Sign out</button>
          </div>
        )}
      </header>
      <main>
        {!me && <Login onDone={loadMe} />}
        {me && open && (
          <ReportView id={open} staff={staff} name={staff ? names[reports.find((r) => r.id === open)?.student_id] : ""}
                      onBack={() => { setOpen(null); refresh(); }} onChanged={refresh} />
        )}
        {me && !open && (
          <>
            {staff && <Upload students={users.filter((u) => u.role === "student")} onUploaded={refresh} />}
            {!staff && <Consent />}
            <div className="card">
              <h3>
                {staff ? "Reports" : "My released reports"} <button onClick={refresh}>Refresh</button>
              </h3>
              <ReportList reports={reports} names={names} onOpen={setOpen} staff={staff} />
            </div>
          </>
        )}
        {err && <p className="err">{err}</p>}
        <p className="note foot">
          AI detection results are estimates and must not be treated as definitive proof of academic misconduct.
        </p>
      </main>
    </>
  );
}
