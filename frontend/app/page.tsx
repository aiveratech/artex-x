"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";

type User = { id: string; email: string; is_active: boolean };
type Project = {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
};

async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...init,
    credentials: "include",
    cache: "no-store",
    headers: { "Content-Type": "application/json", ...init.headers },
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new Error(payload?.detail ?? `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export default function Home() {
  const [user, setUser] = useState<User | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [projectName, setProjectName] = useState("");
  const [projectDescription, setProjectDescription] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadProjects = useCallback(async () => {
    const rows = await api<Project[]>("/api/projects");
    setProjects(rows);
  }, []);

  const loadSession = useCallback(async () => {
    try {
      const current = await api<User>("/api/auth/me");
      setUser(current);
      await loadProjects();
    } catch {
      setUser(null);
      setProjects([]);
    } finally {
      setLoading(false);
    }
  }, [loadProjects]);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  async function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const current = await api<User>(mode === "login" ? "/api/auth/login" : "/api/auth/register", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setUser(current);
      setPassword("");
      await loadProjects();
      setNotice(mode === "login" ? "Signed in successfully." : "Account created. You are signed in.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  }

  async function createProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api<Project>("/api/projects", {
        method: "POST",
        body: JSON.stringify({
          name: projectName,
          description: projectDescription || null,
        }),
      });
      setProjectName("");
      setProjectDescription("");
      await loadProjects();
      setNotice("Project created.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create project.");
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    setBusy(true);
    setError("");
    try {
      await api<void>("/api/auth/logout", { method: "POST" });
      setUser(null);
      setProjects([]);
      setNotice("Signed out.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not sign out.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">A</span><span>ARTEX-X</span></div>
        <p className="nav-label">WORKSPACE</p>
        <a className="nav-item active" href="#overview">Overview</a>
        <a className="nav-item" href="#projects">Projects</a>
        <a className="nav-item" href="#agents">AI Agents</a>
        <div className="sidebar-footer"><span className="status-dot" /> Local-first engine</div>
      </aside>
      <section className="content" id="overview">
        <header className="topbar">
          <div><p className="eyebrow">SECURITY INTELLIGENCE PLATFORM</p><h1>Command Center</h1></div>
          <span className="environment">{user ? user.email : "DEVELOPMENT"}</span>
        </header>

        <section className="hero">
          <div><p className="eyebrow blue">AUTHORIZED SECURITY WORKFLOW</p><h2>Know your attack surface.<br /><span>Strengthen your defenses.</span></h2><p className="hero-copy">Manage explicitly authorized projects, register assets within approved scope, and review every task through an auditable workflow.</p></div>
          <div className="hero-orbit"><div className="orbit-ring" /><div className="orbit-core">AX</div><span className="orbit-node node-one" /><span className="orbit-node node-two" /><span className="orbit-node node-three" /></div>
        </section>

        {error && <p className="feedback error" role="alert">{error}</p>}
        {notice && <p className="feedback success" role="status">{notice}</p>}

        {loading ? (
          <section className="panel auth-panel"><p className="muted">Checking session…</p></section>
        ) : user ? (
          <>
            <div className="section-heading"><div><p className="eyebrow">ACCOUNT</p><h3>Signed in</h3></div><button className="secondary-button" onClick={signOut} disabled={busy}>Sign out</button></div>
            <section className="stats">
              <article className="stat-card"><span className="stat-label">Account</span><strong className="provider">ACTIVE</strong><small>{user.email}</small></article>
              <article className="stat-card"><span className="stat-label">Projects</span><strong>{projects.length}</strong><small>Owned workspaces</small></article>
              <article className="stat-card"><span className="stat-label">Assessments</span><strong>—</strong><small>Execution disabled</small></article>
              <article className="stat-card"><span className="stat-label">AI provider</span><strong className="provider">MOCK</strong><small>Ollama runtime not verified</small></article>
            </section>
            <div className="section-heading" id="projects"><div><p className="eyebrow">WORKSPACE</p><h3>Your projects</h3></div><span className="muted">Private to your account</span></div>
            <section className="workspace-grid">
              <form className="panel project-form" onSubmit={createProject}>
                <h4>Create project</h4>
                <label htmlFor="project-name">Project name</label>
                <input id="project-name" value={projectName} onChange={(event) => setProjectName(event.target.value)} minLength={2} maxLength={160} required placeholder="e.g. Internal web platform" />
                <label htmlFor="project-description">Description <span>(optional)</span></label>
                <textarea id="project-description" value={projectDescription} onChange={(event) => setProjectDescription(event.target.value)} maxLength={4000} rows={3} placeholder="Purpose and ownership context" />
                <button className="primary-button" type="submit" disabled={busy || projectName.trim().length < 2}>{busy ? "Working…" : "Create project"}</button>
              </form>
              <div className="project-list">
                {projects.length ? projects.map((project) => (
                  <article className="project-card" key={project.id}>
                    <div><h4>{project.name}</h4><p>{project.description || "No description provided."}</p><small>Created {new Date(project.created_at).toLocaleDateString()}</small></div>
                    <span className="pill ready">OWNER</span>
                  </article>
                )) : <div className="panel empty-state"><h4>No projects yet</h4><p>Create your first project. Asset registration remains blocked until you add a current authorization record.</p></div>}
              </div>
            </section>
          </>
        ) : (
          <section className="panel auth-panel">
            <div className="section-heading"><div><p className="eyebrow">SECURE WORKSPACE</p><h3>{mode === "login" ? "Sign in to ARTEX-X" : "Create your account"}</h3></div><span className="muted">Session protected</span></div>
            <form className="auth-form" onSubmit={submitAuth}>
              <label htmlFor="email">Email address</label>
              <input id="email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required maxLength={320} />
              <label htmlFor="password">Password</label>
              <input id="password" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={(event) => setPassword(event.target.value)} required minLength={mode === "register" ? 12 : 1} maxLength={128} />
              <button className="primary-button" type="submit" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</button>
            </form>
            <p className="auth-switch">{mode === "login" ? "New to ARTEX-X?" : "Already have an account?"} <button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}> {mode === "login" ? "Create account" : "Sign in"}</button></p>
            <p className="security-note">Passwords are processed by the API using Argon2. Session tokens are stored in HttpOnly cookies.</p>
          </section>
        )}

        <div className="section-heading" id="agents"><div><p className="eyebrow">MULTI-AGENT ENGINE</p><h3>Agent registry</h3></div><span className="muted">v0.1 foundation</span></div>
        <section className="agent-grid">
          <article className="agent-card"><div className="agent-icon">✳</div><div className="agent-info"><h4>Recon Agent</h4><p>Passive asset inventory</p></div><span className="pill ready">READY</span></article>
          <article className="agent-card"><div className="agent-icon">✳</div><div className="agent-info"><h4>Web Security Agent</h4><p>Safe configuration review</p></div><span className="pill ready">READY</span></article>
          <article className="agent-card"><div className="agent-icon">✳</div><div className="agent-info"><h4>Code Audit Agent</h4><p>Source code inspection</p></div><span className="pill planned">PLANNED</span></article>
          <article className="agent-card"><div className="agent-icon">✳</div><div className="agent-info"><h4>Validation Agent</h4><p>Evidence review</p></div><span className="pill planned">PLANNED</span></article>
        </section>
        <footer className="footer">ARTEX-X v0.1 · Authorized assessments only · Local-first AI</footer>
      </section>
    </main>
  );
}
