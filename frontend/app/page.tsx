const agents = [
  { name: "Recon Agent", detail: "Passive asset inventory", state: "Ready" },
  { name: "Web Security Agent", detail: "Safe configuration review", state: "Ready" },
  { name: "Code Audit Agent", detail: "Source code inspection", state: "Planned" },
  { name: "Validation Agent", detail: "Evidence review", state: "Planned" },
];

export default function Home() {
  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">A</span><span>ARTEX-X</span></div>
        <p className="nav-label">WORKSPACE</p>
        <a className="nav-item active" href="#overview">Overview</a>
        <a className="nav-item" href="#projects">Projects</a>
        <a className="nav-item" href="#agents">AI Agents</a>
        <a className="nav-item" href="#findings">Findings</a>
        <a className="nav-item" href="#reports">Reports</a>
        <div className="sidebar-footer"><span className="status-dot" /> Local-first engine</div>
      </aside>
      <section className="content" id="overview">
        <header className="topbar"><div><p className="eyebrow">SECURITY INTELLIGENCE PLATFORM</p><h1>Command Center</h1></div><span className="environment">DEVELOPMENT</span></header>
        <section className="hero">
          <div><p className="eyebrow blue">AUTONOMOUS SECURITY WORKFLOW</p><h2>Know your attack surface.<br /><span>Strengthen your defenses.</span></h2><p className="hero-copy">Coordinate focused security agents across explicitly authorized projects. Every finding is evidence-led and reviewable.</p></div>
          <div className="hero-orbit"><div className="orbit-ring" /><div className="orbit-core">AX</div><span className="orbit-node node-one" /><span className="orbit-node node-two" /><span className="orbit-node node-three" /></div>
        </section>
        <div className="section-heading"><div><p className="eyebrow">OPERATIONS</p><h3>Platform overview</h3></div><span className="muted">Live data will connect in Sprint 1</span></div>
        <section className="stats">
          <article className="stat-card"><span className="stat-label">Active projects</span><strong>—</strong><small>Awaiting API integration</small></article>
          <article className="stat-card"><span className="stat-label">Running assessments</span><strong>—</strong><small>No scans started</small></article>
          <article className="stat-card"><span className="stat-label">Validated findings</span><strong>—</strong><small>Evidence required</small></article>
          <article className="stat-card"><span className="stat-label">AI provider</span><strong className="provider">MOCK</strong><small>Local Ollama adapter included</small></article>
        </section>
        <div className="section-heading" id="agents"><div><p className="eyebrow">MULTI-AGENT ENGINE</p><h3>Agent registry</h3></div><span className="muted">v0.1 foundation</span></div>
        <section className="agent-grid">
          {agents.map((agent) => <article className="agent-card" key={agent.name}><div className="agent-icon">✳</div><div className="agent-info"><h4>{agent.name}</h4><p>{agent.detail}</p></div><span className={agent.state === "Ready" ? "pill ready" : "pill planned"}>{agent.state}</span></article>)}
        </section>
        <footer className="footer">ARTEX-X v0.1 · Authorized assessments only · Local-first AI</footer>
      </section>
    </main>
  );
}
