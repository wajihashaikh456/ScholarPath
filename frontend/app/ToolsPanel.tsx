"use client";

import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import { apiFetch, downloadFile } from "./api";

type Scholarship = { id: string; name: string; essay_word_limit?: number; criteria: { kind: string; hard: boolean; statement?: string; requirement?: string; source_quote: string }[] };
type PlanItem = { scholarship_name: string; item: string; target_date?: string; status: string; source_quote?: string; source_url?: string };
type ChatLine = { role: "user" | "assistant"; text: string };

export default function ToolsPanel() {
  const [items, setItems] = useState<PlanItem[]>([]);
  const [strength, setStrength] = useState<any[]>([]);
  const [gaps, setGaps] = useState<any[]>([]);
  const [scholarships, setScholarships] = useState<Scholarship[]>([]);
  const [draft, setDraft] = useState("");
  const [scholarshipId, setScholarshipId] = useState("");
  const [sopResult, setSopResult] = useState<any>(null);
  const [chat, setChat] = useState<ChatLine[]>([]);
  const [message, setMessage] = useState("");
  const [agent, setAgent] = useState("");
  const [questions, setQuestions] = useState<any[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [suggestions, setSuggestions] = useState<any>(null);
  const [error, setError] = useState("");
  const [accountMessage, setAccountMessage] = useState("");
  const [threadId] = useState(() => {
    if (typeof window === "undefined") return "server-render";
    const existing = sessionStorage.getItem("scholarpath-thread");
    if (existing) return existing;
    const created = crypto.randomUUID();
    sessionStorage.setItem("scholarpath-thread", created);
    return created;
  });

  useEffect(() => { apiFetch("/scholarships").then(r => r.json()).then(setScholarships).catch(() => {}); apiFetch("/gap/report").then(r => r.json()).then(data => { setStrength(data.strength ?? []); setGaps(data.gaps ?? []); }).catch(() => {}); }, []);
  async function loadPlanner() {
    try { setItems(await (await apiFetch("/planner")).json()); } catch { setError("Start the API to load your planner."); }
  }
  async function markDocumentReady(name: string, ready: boolean) {
    try {
      const current = await (await apiFetch("/profile")).json();
      current.documents_ready = { ...current.documents_ready, [name]: ready };
      const saved = await apiFetch("/profile", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(current) });
      if (!saved.ok) throw new Error("Could not save document progress");
      await loadPlanner();
      const report = await (await apiFetch("/gap/report")).json(); setStrength(report.strength ?? []); setGaps(report.gaps ?? []);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not save document progress"); }
  }
  async function submitSop(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError("");
    try {
      const response = await apiFetch("/sop/review", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ scholarship_id: scholarshipId, draft }) });
      const data = await response.json(); if (!response.ok) throw new Error(data.detail ?? "Review could not be completed"); setSopResult(data);
    } catch (e) { setError(e instanceof Error ? e.message : "Review failed"); }
    finally { setBusy(false); }
  }
  async function upload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]; if (!file) return;
    const body = new FormData(); body.append("file", file); setUploadMessage("Extracting fields locally…"); setSuggestions(null);
    try {
      const response = await apiFetch("/profile/upload", { method: "POST", body }); const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? "Upload failed"); setSuggestions(data.suggestions); setUploadMessage(`${data.extracted_characters} characters extracted. Review suggestions before applying them.`);
    } catch (e) { setUploadMessage(e instanceof Error ? e.message : "Upload failed"); }
    e.target.value = "";
  }
  async function applySuggestions() {
    if (!suggestions) return;
    try {
      const current = await (await apiFetch("/profile")).json();
      const degree = current.degrees?.[0] ?? { level: "", completed: false };
      if (suggestions.cgpa) { degree.cgpa = suggestions.cgpa.value; degree.cgpa_scale = suggestions.cgpa.scale; }
      if (suggestions.graduation_year) degree.graduation_year = suggestions.graduation_year;
      current.degrees = [degree];
      const response = await apiFetch("/profile", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(current) });
      if (!response.ok) throw new Error("Could not save the confirmed profile fields");
      setUploadMessage("Confirmed profile fields saved. Contact details from the file were not saved."); setSuggestions(null);
    } catch (e) { setUploadMessage(e instanceof Error ? e.message : "Could not apply suggestions"); }
  }
  async function sendChat(e: FormEvent) {
    e.preventDefault(); if (!message.trim()) return;
    const sent = message.trim(); setMessage(""); setChat(lines => [...lines, { role: "user", text: sent }]); setBusy(true); setAgent("");
    try {
      const response = await apiFetch("/chat/stream", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ thread_id: threadId, message: sent }) });
      if (!response.ok || !response.body) throw new Error("Chat service is unavailable");
      const reader = response.body.getReader(); const decoder = new TextDecoder(); let pending = "";
      while (true) {
        const part = await reader.read(); if (part.done) break; pending += decoder.decode(part.value, { stream: true });
        const frames = pending.split("\n\n"); pending = frames.pop() ?? "";
        for (const frame of frames) {
          const event = frame.match(/^event: (.+)$/m)?.[1]; const data = frame.match(/^data: (.+)$/m)?.[1]; if (!data) continue;
          const payload = JSON.parse(data);
          if (event === "agent") setAgent(payload.agent);
          if (event === "message") setChat(lines => [...lines, { role: "assistant", text: payload.answer }]);
          if (event === "questions") setQuestions(payload.flatMap((item: any) => item.questions ?? []));
        }
      }
    } catch (e) { setChat(lines => [...lines, { role: "assistant", text: e instanceof Error ? e.message : "Chat service unavailable" }]); }
    finally { setBusy(false); }
  }
  async function answerQuestions(e: FormEvent) {
    e.preventDefault(); setBusy(true);
    try {
      const response = await apiFetch(`/questions/${threadId}/answer`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ answers }) });
      const data = await response.json(); if (!response.ok) throw new Error(data.detail ?? "Could not save answers");
      setQuestions([]); setAnswers({}); setChat(lines => [...lines, { role: "assistant", text: "Thanks. I saved those profile details. You can ask for matches again." }]);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not save answers"); }
    finally { setBusy(false); }
  }
  async function removeAccount() {
    if (!window.confirm("Permanently delete your account, profile, and saved chat checkpoints?")) return;
    try {
      const response = await apiFetch("/account", { method: "DELETE" });
      if (!response.ok) throw new Error("Account deletion failed");
      sessionStorage.removeItem("scholarpath-access-token"); window.location.reload();
    } catch (e) { setAccountMessage(e instanceof Error ? e.message : "Account deletion failed"); }
  }

  return <div className="tools-grid">
    <section className="panel tool-panel strength-panel" id="coach"><div className="eyebrow">PROFILE STRENGTH MAP</div><h2>What target programs value</h2><p className="tool-copy">These signals summarize requirements in the current catalog. Soft-skill scores are indicative, not award predictions.</p>{gaps.length > 0 && <div className="gap-items"><h3>Requirements to resolve</h3>{gaps.slice(0, 8).map((gap, i) => <div className="gap-row" key={i}><strong>{gap.scholarship_name}</strong><span>{gap.kind} · {gap.gap_type}</span><small>{gap.explanation} · <a href={gap.source_url} target="_blank">Source ↗</a></small></div>)}</div>}{strength.filter(row => row.demand > 0).map((row, i) => <div className="strength-row" key={i}><div className="strength-label"><strong>{row.dimension.replaceAll("_", " ")}</strong><span>{row.needs_attention ? "Needs attention" : "On track"}</span></div><div className="strength-track"><i style={{ width: `${Math.round(row.level * 100)}%` }}/></div><small>{Math.round(row.level * 100)}% profile signal · {Math.round(row.demand * 100)}% catalog demand</small>{row.source_quotes?.slice(0, 2).map((q: any, j: number) => <blockquote key={j}>{q.quote} <a href={q.source_url} target="_blank">Source ↗</a></blockquote>)}</div>)}{strength.every(row => row.demand === 0) && <div className="small-empty">The strength map fills in when verified scholarship criteria are added.</div>}</section>
    <section className="panel tool-panel" id="planner"><div className="eyebrow">04 — APPLICATION PLANNER</div><h2>Keep your deadlines in view</h2><p className="tool-copy">Checklist dates use catalog deadlines and editable lead-time estimates. Mark documents ready as you complete them.</p><button className="secondary" onClick={() => void loadPlanner()}>Load my timeline</button> <button className="secondary-link" onClick={() => void downloadFile("/planner/calendar.ics", "scholarpath.ics")}>Download .ics</button><button className="secondary-link" onClick={() => void downloadFile("/reports/gaps.pdf", "scholarpath-gap-report.pdf")}>Export gap report PDF</button>{items.map((item, i) => <div className="plan-row" key={i}><span>{item.target_date ?? "Date unknown"}</span><strong>{item.scholarship_name}</strong><small>{item.item} · {item.status}{item.source_url && <> · <a href={item.source_url} target="_blank">Source ↗</a></>}</small>{item.item !== "Scholarship deadline" && <label className="ready-check"><input type="checkbox" onChange={e => void markDocumentReady(item.item, e.target.checked)}/> Mark ready</label>}</div>)}{items.length === 0 && <div className="small-empty">Load the timeline to see your catalog items here.</div>}</section>
    <section className="panel tool-panel"><div className="eyebrow">05 — CV / TRANSCRIPT</div><h2>Bring in profile details</h2><p className="tool-copy">PDF, DOCX, and images are parsed for suggestions. Nothing is saved until you confirm it.</p><label className="upload-control">Choose a file<input type="file" accept=".pdf,.docx,.png,.jpg,.jpeg,.webp" onChange={upload}/></label><p className="tool-copy">{uploadMessage}</p>{suggestions && <><pre className="suggestion">{JSON.stringify(suggestions, null, 2)}</pre><button className="secondary" onClick={() => void applySuggestions()}>Confirm and save structured fields</button></>}</section>
    <section className="panel tool-panel" id="essay-review"><div className="eyebrow">06 — SOP REVIEW</div><h2>Feedback that keeps your voice</h2><p className="tool-copy">Your draft is sent to the model provider configured on this server for rubric feedback. Quotes are checked against the draft; word count is computed in code.</p><form onSubmit={submitSop}><label>Scholarship<select value={scholarshipId} onChange={e => setScholarshipId(e.target.value)} required><option value="">Choose a verified scholarship</option>{scholarships.map(s => <option value={s.id} key={s.id}>{s.name}</option>)}</select></label><label>Statement of purpose<textarea minLength={200} maxLength={20000} value={draft} onChange={e => setDraft(e.target.value)} placeholder="Paste your draft (200–20,000 characters)…" required/></label><button className="secondary" disabled={busy || !scholarshipId}>Review draft · {draft.trim() ? draft.trim().split(/\s+/).length : 0} words</button></form>{sopResult && <div className="review-output"><strong>{sopResult.word_count} words{sopResult.word_limit ? ` / ${sopResult.word_limit}` : ""}</strong>{sopResult.rubric?.map((item: any, i: number) => <p key={i}><b>{item.name}: {item.score}/4</b><br/>{item.advice}<blockquote>{item.quote_verified ? `“${item.evidence_quote}”` : "No verified evidence quote returned."}</blockquote></p>)}<small>{sopResult.notice}</small></div>}</section>
    <section className="panel tool-panel chat-panel"><div className="eyebrow">07 — SCHOLARPATH ASSISTANT</div><h2>Ask about your next step</h2><div className="chat-messages">{chat.length === 0 && <p className="tool-copy">Ask about matches, gaps, deadlines, or what to prepare. Activity appears as the workflow runs.</p>}{chat.map((line, i) => <div className={`chat-line ${line.role}`} key={i}><span>{line.role === "user" ? "YOU" : "SCHOLARPATH"}</span>{line.text}</div>)}</div>{agent && <div className="active-agent">● Active step: {agent.replaceAll("_", " ")}</div>}{questions.length > 0 && <form onSubmit={answerQuestions} className="question-box">{questions.map(q => <label key={q.key}>{q.question}<input value={answers[q.key] ?? ""} onChange={e => setAnswers(a => ({ ...a, [q.key]: e.target.value }))} required/></label>)}<button className="secondary">Save answer</button></form>}<form onSubmit={sendChat} className="chat-form"><input value={message} onChange={e => setMessage(e.target.value)} placeholder="What do you want to figure out?"/><button className="primary" disabled={busy}>Send →</button></form></section>
    <section className="panel tool-panel account-panel"><div className="eyebrow">ACCOUNT & PRIVACY</div><h2>Your data controls</h2><p className="tool-copy">Export your profile as JSON or remove the account, profile, and saved chat checkpoints.</p><button className="secondary" onClick={() => void downloadFile("/profile/export", "scholarpath-profile.json")}>Export profile</button><button className="danger-button" onClick={() => void removeAccount()}>Delete account data</button>{accountMessage && <p className="tool-copy">{accountMessage}</p>}</section>
    {error && <div className="notice tool-notice">{error}</div>}
  </div>;
}
