"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";

type User = { id: string; email: string; is_active: boolean };
type Project = { id: string; name: string; description: string | null; created_at: string };
type Authorization = {
  id: string; scope: string[]; approval_reference: string; approved_at: string;
  expires_at: string; revoked_at: string | null;
};
type Asset = { id: string; project_id: string; kind: "domain" | "ip" | "url"; identifier: string; created_at: string };
type Task = { id: string; project_id: string; asset_id: string; task_type: "inventory" | "configuration_review" | "source_review"; status: string; created_at: string; updated_at: string; cancelled_at: string | null; finished_at: string | null; result_summary: string | null };
type Health = { api: "ok" | "error"; database: "connected" | "error" };

async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...init, credentials: "include", cache: "no-store",
    headers: { "Content-Type": "application/json", ...init.headers },
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new Error(payload?.detail ?? `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

function dateLabel(value: string) {
  return new Date(value).toLocaleString();
}

export default function Home() {
  const [user, setUser] = useState<User | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [authorizations, setAuthorizations] = useState<Authorization[]>([]);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [health, setHealth] = useState<Health>({ api: "error", database: "error" });
  const [taskAssetId, setTaskAssetId] = useState("");
  const [taskType, setTaskType] = useState<Task["task_type"]>("inventory");
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [projectName, setProjectName] = useState("");
  const [projectDescription, setProjectDescription] = useState("");
  const [scopeText, setScopeText] = useState("");
  const [approvalReference, setApprovalReference] = useState("");
  const [expiresAt, setExpiresAt] = useState("");
  const [confirmAuthorized, setConfirmAuthorized] = useState(false);
  const [assetKind, setAssetKind] = useState<"domain" | "ip" | "url">("domain");
  const [assetIdentifier, setAssetIdentifier] = useState("");
  const [loading, setLoading] = useState(true);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const selectedProject = projects.find((project) => project.id === selectedProjectId) ?? null;

  const loadProjects = useCallback(async () => {
    const rows = await api<Project[]>("/api/projects");
    setProjects(rows);
    setSelectedProjectId((current) => current && rows.some((row) => row.id === current) ? current : rows[0]?.id ?? "");
  }, []);

  const loadProjectDetails = useCallback(async (projectId: string) => {
    if (!projectId) { setAuthorizations([]); setAssets([]); setTasks([]); return; }
    setDetailsLoading(true);
    try {
      const [authorizationRows, assetRows, taskRows] = await Promise.all([
        api<Authorization[]>(`/api/projects/${projectId}/authorizations`),
        api<Asset[]>(`/api/projects/${projectId}/assets`),
        api<Task[]>(`/api/projects/${projectId}/tasks`),
      ]);
      setAuthorizations(authorizationRows);
      setAssets(assetRows);
      setTasks(taskRows);
      setTaskAssetId((current) => current && assetRows.some((asset) => asset.id === current) ? current : assetRows[0]?.id ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load project details.");
    } finally {
      setDetailsLoading(false);
    }
  }, []);

  const loadSession = useCallback(async () => {
    try {
      const current = await api<User>("/api/auth/me");
      setUser(current);
      await loadProjects();
    } catch {
      setUser(null); setProjects([]); setSelectedProjectId("");
    } finally { setLoading(false); }
  }, [loadProjects]);

  useEffect(() => { void loadSession(); }, [loadSession]);
  useEffect(() => {
    let active = true;
    Promise.allSettled([
      api<{ status: string }>("/api/health"),
      api<{ status: string }>("/api/health/database"),
    ]).then(([apiResult, databaseResult]) => {
      if (!active) return;
      setHealth({
        api: apiResult.status === "fulfilled" ? "ok" : "error",
        database: databaseResult.status === "fulfilled" ? "connected" : "error",
      });
    });
    return () => { active = false; };
  }, []);
  useEffect(() => { if (user && selectedProjectId) void loadProjectDetails(selectedProjectId); }, [user, selectedProjectId, loadProjectDetails]);

  async function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const current = await api<User>(mode === "login" ? "/api/auth/login" : "/api/auth/register", {
        method: "POST", body: JSON.stringify({ email, password }),
      });
      setUser(current); setPassword(""); await loadProjects();
      setNotice(mode === "login" ? "Signed in successfully." : "Account created. You are signed in.");
    } catch (err) { setError(err instanceof Error ? err.message : "Authentication failed."); }
    finally { setBusy(false); }
  }

  async function createProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const created = await api<Project>("/api/projects", {
        method: "POST", body: JSON.stringify({ name: projectName, description: projectDescription || null }),
      });
      setProjectName(""); setProjectDescription(""); await loadProjects(); setSelectedProjectId(created.id);
      setNotice("Project created.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not create project."); }
    finally { setBusy(false); }
  }

  async function createAuthorization(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedProjectId) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const scope = scopeText.split(/[\n,;]+/).map((entry) => entry.trim()).filter(Boolean);
      await api<Authorization>(`/api/projects/${selectedProjectId}/authorizations`, {
        method: "POST",
        body: JSON.stringify({
          scope, approval_reference: approvalReference,
          expires_at: new Date(expiresAt).toISOString(), confirm_authorized: confirmAuthorized,
        }),
      });
      setScopeText(""); setApprovalReference(""); setConfirmAuthorized(false); setExpiresAt("");
      await loadProjectDetails(selectedProjectId);
      setNotice("Authorization record added. Remember: the reference and confirmation are user-provided, not independently verified.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not create authorization."); }
    finally { setBusy(false); }
  }

  async function revokeAuthorization(authorizationId: string) {
    if (!selectedProjectId || !window.confirm("Revoke this authorization? Assets covered only by this record will no longer qualify for new tasks.")) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await api<Authorization>(`/api/projects/${selectedProjectId}/authorizations/${authorizationId}/revoke`, { method: "POST" });
      await loadProjectDetails(selectedProjectId); setNotice("Authorization revoked.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not revoke authorization."); }
    finally { setBusy(false); }
  }

  async function createAsset(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedProjectId) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await api<Asset>(`/api/projects/${selectedProjectId}/assets`, {
        method: "POST", body: JSON.stringify({ kind: assetKind, identifier: assetIdentifier }),
      });
      setAssetIdentifier(""); await loadProjectDetails(selectedProjectId); setNotice("Asset registered within approved scope.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not register asset."); }
    finally { setBusy(false); }
  }

  async function createTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedProjectId || !taskAssetId) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await api<Task>(`/api/projects/${selectedProjectId}/tasks`, {
        method: "POST", body: JSON.stringify({ asset_id: taskAssetId, task_type: taskType }),
      });
      await loadProjectDetails(selectedProjectId);
      setNotice("Task queued. Execution remains disabled; the safe worker will mark it blocked without contacting the target.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not queue task."); }
    finally { setBusy(false); }
  }

  async function cancelTask(taskId: string) {
    if (!selectedProjectId || !window.confirm("Cancel this queued task?")) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await api<Task>(`/api/projects/${selectedProjectId}/tasks/${taskId}/cancel`, { method: "POST" });
      await loadProjectDetails(selectedProjectId);
      setNotice("Queued task cancelled.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not cancel task."); }
    finally { setBusy(false); }
  }

  async function signOut() {
    setBusy(true); setError("");
    try {
      await api<void>("/api/auth/logout", { method: "POST" });
      setUser(null); setProjects([]); setSelectedProjectId(""); setAuthorizations([]); setAssets([]); setTasks([]); setMode("login"); setNotice("Signed out.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not sign out."); }
    finally { setBusy(false); }
  }

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">A</span><span>ARTEX-X</span></div>
        <p className="nav-label">WORKSPACE</p>
        <a className="nav-item active" href="#overview">Overview</a>
        <a className="nav-item" href="#projects">Projects</a>
        <a className="nav-item" href="#scope">Authorization & scope</a>
        <a className="nav-item" href="#assets">Assets</a>
        <a className="nav-item" href="#tasks">Tasks</a>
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
              <article className="stat-card"><span className="stat-label">API status</span><strong className={health.api === "ok" ? "provider" : "health-error"}>{health.api === "ok" ? "ONLINE" : "UNAVAILABLE"}</strong><small>Application endpoint</small></article>
              <article className="stat-card"><span className="stat-label">Database</span><strong className={health.database === "connected" ? "provider" : "health-error"}>{health.database === "connected" ? "CONNECTED" : "UNAVAILABLE"}</strong><small>Database health check</small></article>
              <article className="stat-card"><span className="stat-label">Account</span><strong className="provider">ACTIVE</strong><small>{user.email}</small></article>
              <article className="stat-card"><span className="stat-label">Projects</span><strong>{projects.length}</strong><small>Owned workspaces</small></article>
              <article className="stat-card"><span className="stat-label">Registered assets</span><strong>{assets.length}</strong><small>Selected project</small></article>
              <article className="stat-card"><span className="stat-label">AI provider</span><strong className="provider">MOCK</strong><small>Execution disabled</small></article>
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
                  <button type="button" className={`project-card project-select ${selectedProjectId === project.id ? "selected" : ""}`} key={project.id} onClick={() => setSelectedProjectId(project.id)}>
                    <span><strong>{project.name}</strong><small>{project.description || "No description provided."}</small><small>Created {new Date(project.created_at).toLocaleDateString()}</small></span>
                    <span className="pill ready">{selectedProjectId === project.id ? "SELECTED" : "OPEN"}</span>
                  </button>
                )) : <div className="panel empty-state"><h4>No projects yet</h4><p>Create your first project. Asset registration remains blocked until you add a current authorization record.</p></div>}
              </div>
            </section>

            {selectedProject && <>
              <div className="section-heading" id="scope"><div><p className="eyebrow">PERMISSION CONTROL</p><h3>Authorization & scope</h3></div><span className="muted">{selectedProject.name}</span></div>
              <section className="workspace-grid">
                <form className="panel project-form" onSubmit={createAuthorization}>
                  <h4>Add authorization record</h4>
                  <p className="form-help">Enter one domain, IP address, or explicit wildcard per line. Example: example.com or *.example.com.</p>
                  <label htmlFor="scope-entries">Approved scope entries</label>
                  <textarea id="scope-entries" value={scopeText} onChange={(event) => setScopeText(event.target.value)} rows={4} required placeholder={"example.com\n*.staging.example.com\n203.0.113.10"} />
                  <label htmlFor="approval-reference">Approval / contract reference</label>
                  <input id="approval-reference" value={approvalReference} onChange={(event) => setApprovalReference(event.target.value)} minLength={3} maxLength={200} required placeholder="Internal ticket or contract reference" />
                  <label htmlFor="authorization-expiry">Authorization expires</label>
                  <input id="authorization-expiry" type="datetime-local" value={expiresAt} onChange={(event) => setExpiresAt(event.target.value)} required />
                  <label className="confirm-row"><input type="checkbox" checked={confirmAuthorized} onChange={(event) => setConfirmAuthorized(event.target.checked)} required /> I confirm I have explicit permission for every listed target.</label>
                  <button className="primary-button" type="submit" disabled={busy || !confirmAuthorized || !scopeText.trim() || !expiresAt}>{busy ? "Saving…" : "Save authorization"}</button>
                  <p className="security-note">This records your attestation and reference only. ARTEX-X does not independently verify ownership, contracts, or third-party permission.</p>
                </form>
                <div className="record-list">
                  {detailsLoading ? <div className="panel empty-state"><p>Loading project records…</p></div> : authorizations.length ? authorizations.map((record) => {
                    const expired = new Date(record.expires_at).getTime() <= Date.now();
                    const state = record.revoked_at ? "REVOKED" : expired ? "EXPIRED" : "ACTIVE";
                    return <article className="panel record-card" key={record.id}>
                      <div className="record-top"><strong>{record.approval_reference}</strong><span className={`pill ${state === "ACTIVE" ? "ready" : "planned"}`}>{state}</span></div>
                      <p className="scope-values">{record.scope.join(" · ")}</p>
                      <small>Expires {dateLabel(record.expires_at)}</small>
                      {record.revoked_at && <small>Revoked {dateLabel(record.revoked_at)}</small>}
                      {!record.revoked_at && !expired && <button type="button" className="secondary-button revoke-button" onClick={() => void revokeAuthorization(record.id)} disabled={busy}>Revoke authorization</button>}
                    </article>;
                  }) : <div className="panel empty-state"><h4>No authorization records</h4><p>Add a current permission record before registering any assets.</p></div>}
                </div>
              </section>

              <div className="section-heading" id="tasks"><div><p className="eyebrow">ASSESSMENT OPERATIONS</p><h3>Task queue & history</h3></div><span className="muted">{tasks.length} recorded tasks</span></div>
              <section className="workspace-grid">
                <form className="panel project-form" onSubmit={createTask}>
                  <h4>Queue assessment task</h4>
                  <label htmlFor="task-asset">Registered asset</label>
                  <select id="task-asset" value={taskAssetId} onChange={(event) => setTaskAssetId(event.target.value)} required disabled={!assets.length}>
                    {assets.map((asset) => <option value={asset.id} key={asset.id}>{asset.identifier} ({asset.kind})</option>)}
                  </select>
                  <label htmlFor="task-type">Review type</label>
                  <select id="task-type" value={taskType} onChange={(event) => setTaskType(event.target.value as Task["task_type"])}>
                    <option value="inventory">Asset inventory</option>
                    <option value="configuration_review">Configuration review</option>
                    <option value="source_review">Source review</option>
                  </select>
                  <button className="primary-button" type="submit" disabled={busy || !assets.length || !authorizations.some((item) => !item.revoked_at && new Date(item.expires_at).getTime() > Date.now())}>{busy ? "Working…" : "Add to queue"}</button>
                  <p className="security-note">Queueing creates a task record only. No scan or network request is started. The current worker marks tasks blocked because execution is disabled.</p>
                </form>
                <div className="record-list">
                  {detailsLoading ? <div className="panel empty-state"><p>Loading task history…</p></div> : tasks.length ? tasks.map((task) => {
                    const asset = assets.find((item) => item.id === task.asset_id);
                    return <article className="panel record-card" key={task.id}>
                      <div className="record-top"><strong>{task.task_type.replaceAll("_", " ")}</strong><span className={`pill ${task.status === "queued" ? "ready" : "planned"}`}>{task.status.toUpperCase()}</span></div>
                      <p className="scope-values">{asset?.identifier ?? task.asset_id}</p>
                      <small>Created {dateLabel(task.created_at)}</small>
                      {task.finished_at && <small>Finished {dateLabel(task.finished_at)}</small>}
                      {task.result_summary && <p className="task-summary">{task.result_summary}</p>}
                      {task.status === "queued" && <button type="button" className="secondary-button revoke-button" onClick={() => void cancelTask(task.id)} disabled={busy}>Cancel queued task</button>}
                    </article>;
                  }) : <div className="panel empty-state"><h4>No assessment tasks</h4><p>Choose a registered asset and queue a review. Execution remains disabled in this foundation release.</p></div>}
                </div>
              </section>

              <div className="section-heading" id="assets"><div><p className="eyebrow">ATTACK SURFACE INVENTORY</p><h3>Registered assets</h3></div><span className="muted">Scope-gated registration</span></div>
              <section className="workspace-grid">
                <form className="panel project-form" onSubmit={createAsset}>
                  <h4>Register asset</h4>
                  <label htmlFor="asset-kind">Asset type</label>
                  <select id="asset-kind" value={assetKind} onChange={(event) => setAssetKind(event.target.value as "domain" | "ip" | "url")}>
                    <option value="domain">Domain</option><option value="ip">IP address</option><option value="url">HTTPS URL</option>
                  </select>
                  <label htmlFor="asset-identifier">Asset identifier</label>
                  <input id="asset-identifier" value={assetIdentifier} onChange={(event) => setAssetIdentifier(event.target.value)} required maxLength={512} placeholder={assetKind === "domain" ? "app.example.com" : assetKind === "ip" ? "203.0.113.10" : "https://app.example.com"} />
                  <button className="primary-button" type="submit" disabled={busy || !assetIdentifier.trim() || !authorizations.some((item) => !item.revoked_at && new Date(item.expires_at).getTime() > Date.now())}>{busy ? "Saving…" : "Register asset"}</button>
                  <p className="security-note">The API checks that the asset matches a current authorization scope. Registration does not initiate network activity.</p>
                </form>
                <div className="record-list">
                  {detailsLoading ? <div className="panel empty-state"><p>Loading assets…</p></div> : assets.length ? assets.map((asset) => (
                    <article className="panel record-card" key={asset.id}>
                      <div className="record-top"><strong>{asset.identifier}</strong><span className="pill planned">{asset.kind.toUpperCase()}</span></div>
                      <small>Added {dateLabel(asset.created_at)}</small>
                    </article>
                  )) : <div className="panel empty-state"><h4>No assets registered</h4><p>Register only targets covered by an active authorization record.</p></div>}
                </div>
              </section>
            </>}
          </>
        ) : (
          <section className="panel auth-panel">
            <div className="section-heading"><div><p className="eyebrow">SECURE WORKSPACE</p><h3>{mode === "login" ? "Sign in to ARTEX-X" : "Create your account"}</h3></div><span className="muted">Session protected</span></div>
            <form className="auth-form" onSubmit={submitAuth}>
              <label htmlFor="email">Email address</label><input id="email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required maxLength={320} />
              <label htmlFor="password">Password</label><input id="password" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={(event) => setPassword(event.target.value)} required minLength={mode === "register" ? 12 : 1} maxLength={128} />
              <button className="primary-button" type="submit" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</button>
            </form>
            <p className="auth-switch">{mode === "login" ? "New to ARTEX-X?" : "Already have an account?"} <button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>{mode === "login" ? "Create account" : "Sign in"}</button></p>
            <p className="security-note">Passwords are processed by the API using Argon2. Session tokens are stored in HttpOnly cookies.</p>
          </section>
        )}
        <div className="section-heading" id="agents"><div><p className="eyebrow">MULTI-AGENT ENGINE</p><h3>Agent registry</h3></div><span className="muted">v0.1 foundation</span></div>
        <section className="agent-grid">
          <article className="agent-card"><div className="agent-icon">✳</div><div className="agent-info"><h4>Recon Agent</h4><p>Passive asset inventory</p></div><span className="pill planned">NOT CONNECTED</span></article>
          <article className="agent-card"><div className="agent-icon">✳</div><div className="agent-info"><h4>Web Security Agent</h4><p>Safe configuration review</p></div><span className="pill planned">NOT CONNECTED</span></article>
          <article className="agent-card"><div className="agent-icon">✳</div><div className="agent-info"><h4>Code Audit Agent</h4><p>Source code inspection</p></div><span className="pill planned">PLANNED</span></article>
          <article className="agent-card"><div className="agent-icon">✳</div><div className="agent-info"><h4>Validation Agent</h4><p>Evidence review</p></div><span className="pill planned">PLANNED</span></article>
        </section>
        <footer className="footer">ARTEX-X v0.1 · Authorized assessments only · Local-first AI</footer>
      </section>
    </main>
  );
}
