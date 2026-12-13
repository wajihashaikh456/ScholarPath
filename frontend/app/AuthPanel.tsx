"use client";

import { FormEvent, useState } from "react";
import { apiFetch } from "./api";

export default function AuthPanel({ onSignedIn }: { onSignedIn: () => void }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError("");
    try {
      const response = await apiFetch(`/auth/${mode}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? "Could not sign in");
      sessionStorage.setItem("scholarpath-access-token", data.access_token);
      onSignedIn();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not sign in"); }
    finally { setBusy(false); }
  }
  return <main className="auth-screen"><section className="panel auth-panel"><span className="brand-mark">S</span><div className="eyebrow">SCHOLARPATH ACCOUNT</div><h1>{mode === "login" ? "Welcome back." : "Create your account."}</h1><p>Your profile and scholarship plans are private to your account.</p><form onSubmit={submit}><label>Email<input type="email" value={email} onChange={e => setEmail(e.target.value)} required autoComplete="email"/></label><label>Password<input type="password" minLength={mode === "register" ? 12 : 1} maxLength={128} value={password} onChange={e => setPassword(e.target.value)} required autoComplete={mode === "register" ? "new-password" : "current-password"}/></label>{mode === "register" && <small>Use at least 12 characters. Passwords are hashed before storage.</small>}{error && <div className="warning">{error}</div>}<button className="primary" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}<span>→</span></button></form><button className="auth-toggle" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>{mode === "login" ? "New to ScholarPath? Create an account" : "Already registered? Sign in"}</button></section></main>;
}
