"use client";

import { FormEvent, useEffect, useState } from "react";
import ToolsPanel from "./ToolsPanel";
import AuthPanel from "./AuthPanel";
import { apiFetch } from "./api";

type Profile = { nationality?: string; age?: number; degrees: { level: string; field?: string; institution?: string; cgpa?: number; cgpa_scale?: number; completed: boolean }[]; language_scores: Record<string, number>; work_experience_years?: number; documents: string[] };
type Criterion = { criterion_id: string; kind: string; status: string; reason: string; source_quote: string; source_url: string };
type Match = { scholarship_id: string; scholarship_name: string; overall: string; deadline?: string; verified_at?: string; catalog_status?: string; trust_level?: string; fee_warning?: boolean; trust_notes?: string[]; criteria: Criterion[] };
const empty: Profile = { degrees: [{ level: "Master's", completed: false }], language_scores: {}, documents: [] };

export default function Home() {
  const [profile, setProfile] = useState<Profile>(empty);
  const [matches, setMatches] = useState<Match[]>([]);
  const [actions, setActions] = useState<any[]>([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState("Overview");
  const [authRequired, setAuthRequired] = useState(false);
  const [authKnown, setAuthKnown] = useState(false);
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    apiFetch("/auth/config").then(r => r.json()).then(config => {
      const required = Boolean(config.required); const token = sessionStorage.getItem("scholarpath-access-token");
      setAuthRequired(required); setSignedIn(!required || Boolean(token)); setAuthKnown(true);
    }).catch(() => { setAuthKnown(true); setNotice("Start the API to connect your profile."); });
  }, []);
  useEffect(() => { if (signedIn) apiFetch("/profile").then(async r => { if (r.status === 401 && authRequired) { sessionStorage.removeItem("scholarpath-access-token"); setSignedIn(false); return empty; } return r.ok ? r.json() : empty; }).then(p => setProfile(p)).catch(() => setNotice("Start the API to connect your profile.")); }, [signedIn, authRequired]);
  async function refresh() {
    setBusy(true);
    try {
      const p = await apiFetch("/profile", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(profile) });
      if (!p.ok) throw new Error("Could not save profile");
      const [m, a] = await Promise.all([apiFetch("/matches"), apiFetch("/gap/actions")]);
      setMatches(await m.json()); setActions(await a.json()); setNotice("Profile saved. Results use the current verified catalog.");
    } catch { setNotice("Could not reach ScholarPath API. Start the backend on port 8000 and try again."); }
    finally { setBusy(false); }
  }
  function submit(e: FormEvent) { e.preventDefault(); void refresh(); }
  function updateDegree(key: string, value: string) {
    setProfile(p => {
      const current = p.degrees[0] ?? { level: "", completed: false };
      const degree = { ...current };
      if (key === "level" || key === "field" || key === "institution" || key === "cgpa_scale") Object.assign(degree, { [key]: value || undefined });
      if (key === "cgpa") Object.assign(degree, { cgpa: value === "" ? undefined : Number(value) });
      return { ...p, degrees: [degree] };
    });
  }

  if (!authKnown) return <main className="auth-screen"><p>Connecting to ScholarPath…</p></main>;
  if (authRequired && !signedIn) return <AuthPanel onSignedIn={() => setSignedIn(true)}/>;

  return <main className="shell">
    <aside className="sidebar"><a className="brand" href="#"><span className="brand-mark">S</span><span>scholarpath<small>YOUR FUNDING COMPASS</small></span></a><div className="side-label">WORKSPACE</div>
      {["Overview", "Scholarships", "Gap coach", "Planner", "Essay review"].map((x, i) => <button key={x} className={`nav ${tab === x ? "selected" : ""}`} onClick={() => { setTab(x); const target = document.getElementById(({ "Scholarships": "results", "Gap coach": "coach", "Planner": "planner", "Essay review": "essay-review" } as Record<string, string>)[x]); if (target) target.scrollIntoView({ behavior: "smooth", block: "start" }); else window.scrollTo({ top: 0, behavior: "smooth" }); }}><span>{["◫", "◇", "⌁", "▦", "✳"][i]}</span>{x}{x === "Scholarships" && <b>{matches.length}</b>}</button>)}
      <div className="sidebar-bottom"><div className="verified-dot"/> Only sourced criteria<br/><small>Every rule links back to its source.</small></div>
    </aside>
    <section className="main"><header><div className="crumb">Workspace <span>/</span> {tab}</div>{authRequired && <button className="avatar signout" onClick={() => { sessionStorage.removeItem("scholarpath-access-token"); setSignedIn(false); }}>Sign out</button>}</header>
      <div className="content"><div className="eyebrow"><i/> YOUR PERSONAL FUNDING MAP</div><h1>Make your next move<br/><em>count.</em></h1><p className="intro">See where you stand, what to strengthen, and which scholarships are worth your time.</p>
      {notice && <div className="notice">{notice}</div>}
      <div className="stats"><div><span>YOUR MATCHES</span><strong>{matches.length ? matches.filter(m => ["ELIGIBLE", "LIKELY"].includes(m.overall)).length : "—"}</strong><small>in the verified catalog</small></div><div><span>GAPS TO WORK ON</span><strong>{actions.length || "—"}</strong><small>ranked by potential impact</small></div><div><span>PROFILE STATUS</span><strong className="ready">{profile.nationality ? "IN PROGRESS" : "GET STARTED"}</strong><small>saved to the local demo API</small></div></div>
      <div className="columns"><section className="panel profile-panel"><div className="panel-head"><div><div className="eyebrow">01 — YOUR PROFILE</div><h2>Start with the basics</h2></div><span className="step">2 MIN</span></div>
        <form onSubmit={submit}><div className="field-grid"><label>Nationality<input value={profile.nationality ?? ""} onChange={e => setProfile(p => ({ ...p, nationality: e.target.value }))} placeholder="e.g. Pakistani"/></label><label>Age<input type="number" min="0" value={profile.age ?? ""} onChange={e => setProfile(p => ({ ...p, age: e.target.value === "" ? undefined : Number(e.target.value) }))} placeholder="Your age"/></label><label>Degree level<input value={profile.degrees[0]?.level ?? ""} onChange={e => updateDegree("level", e.target.value)} placeholder="Bachelor's"/></label><label>Field of study<input value={profile.degrees[0]?.field ?? ""} onChange={e => updateDegree("field", e.target.value)} placeholder="Computer science"/></label><label>CGPA<input type="number" step="0.01" min="0" value={profile.degrees[0]?.cgpa ?? ""} onChange={e => updateDegree("cgpa", e.target.value)} placeholder="3.50"/></label><label>CGPA scale<input value={profile.degrees[0]?.cgpa_scale ?? ""} onChange={e => updateDegree("cgpa_scale", e.target.value)} placeholder="4.0, percentage, division"/></label><label>IELTS overall<input type="number" step="0.5" min="0" max="9" value={profile.language_scores.IELTS ?? ""} onChange={e => setProfile(p => { const scores = { ...p.language_scores }; if (e.target.value === "") delete scores.IELTS; else scores.IELTS = Number(e.target.value); return { ...p, language_scores: scores }; })} placeholder="Not taken yet"/></label><label>Work experience (years)<input type="number" step="0.5" min="0" value={profile.work_experience_years ?? ""} onChange={e => setProfile(p => ({ ...p, work_experience_years: e.target.value === "" ? undefined : Number(e.target.value) }))} placeholder="0"/></label></div><button className="primary" disabled={busy}>{busy ? "Checking…" : "Save profile & find my matches"}<span>→</span></button></form>
      </section><section className="panel coach-panel"><div className="panel-head"><div><div className="eyebrow">02 — YOUR NEXT STEPS</div><h2>A clearer path forward</h2></div><span className="sparkle">✳</span></div>{actions.length ? actions.slice(0, 4).map((a, i) => <div className="action" key={i}><span className="action-num">0{i + 1}</span><div><strong>{Object.entries(a.change).map(([k,v]) => `${k.replaceAll("_", " ")}: ${v}`).join(" · ")}</strong><small>{a.unlocks.length} potential match{a.unlocks.length === 1 ? "" : "es"} · {a.effort_weeks} weeks estimated</small></div></div>) : <div className="empty-state"><div className="orbit">✳</div><p>Once your profile is saved, we’ll map the requirements you meet and surface practical next steps.</p><span>YOUR PLAN, BUILT FROM REAL CRITERIA</span></div>}</section></div>
      <section className="results" id="results"><div className="results-head"><div><div className="eyebrow">03 — SCHOLARSHIP MATCHES</div><h2>Opportunities for you</h2></div></div>{matches.length === 0 ? <div className="catalog-empty"><span>◇</span><div><strong>Your match list will appear here</strong><p>The current catalog has no verified scholarships yet. Add official, source-checked programs to begin matching.</p></div><span className="source-tag">SOURCE CHECK REQUIRED</span></div> : matches.map(m => <article className="match" key={m.scholarship_id}><div><h3>{m.scholarship_name}</h3><small>{m.deadline ? `Deadline ${m.deadline}` : "Deadline not stated"} · Verified {m.verified_at ?? "date unavailable"}{m.trust_level && ` · ${m.trust_level}`}</small>{m.catalog_status && m.catalog_status !== "ACTIVE" && <p className="warning">This source is {m.catalog_status.toLowerCase().replace("_", " ")}; confirm details manually before relying on this result.</p>}{m.fee_warning && <p className="warning">Review source carefully: {m.trust_notes?.join("; ")}</p>}</div><span className={`badge ${m.overall.toLowerCase()}`}>{m.overall.replace("_", " ")}</span><details><summary>View requirements ({m.criteria.length})</summary>{m.criteria.map(c => <div key={c.criterion_id} className="criterion"><b>{c.status}</b> · {c.reason}<blockquote>{c.source_quote} <a href={c.source_url} target="_blank">Source ↗</a></blockquote></div>)}</details></article>)}</section>
      <div id="coach"><ToolsPanel/></div>
      <footer>ScholarPath helps you prepare; always confirm current rules on the official scholarship page.<span>BUILT FOR YOUR NEXT CHAPTER · 2026</span></footer></div>
    </section>
  </main>;
}
