import { useCallback, useEffect, useState } from "react";

const api = async (path, token, options = {}) => {
  const headers = { ...options.headers };
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(`/api${path}`, { ...options, headers });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = body.detail;
    throw new Error(typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return body;
};

function BrandMark({ compact = false }) {
  return (
    <span className={`brand-mark${compact ? " brand-mark--compact" : ""}`} aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none">
        <path d="M12 2.8 20 6v5.6c0 5-3.4 8.5-8 9.8-4.6-1.3-8-4.8-8-9.8V6l8-3.2Z" />
        <path d="m8.6 12 2.2 2.2 4.8-4.8" />
      </svg>
    </span>
  );
}

function ArrowIcon({ className = "" }) {
  return <svg className={className} viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="M4 10h11m-4-4 4 4-4 4" /></svg>;
}

function NavIcon({ type }) {
  const shapes = {
    overview: <><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="5" rx="1.5" /><rect x="14" y="11" width="7" height="10" rx="1.5" /><rect x="3" y="13" width="7" height="8" rx="1.5" /></>,
    transactions: <><path d="M4 5h16M4 12h16M4 19h16" /><circle cx="7" cy="5" r="1" /><circle cx="17" cy="12" r="1" /><circle cx="10" cy="19" r="1" /></>,
    alerts: <><path d="M12 3 21 19H3L12 3Z" /><path d="M12 9v4m0 3h.01" /></>,
    model: <><path d="M4 19V5m0 14h16" /><path d="m7 15 3-4 3 2 5-6" /></>,
    cards: <><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3 10h18m-14 5h4" /></>,
    demo: <><path d="M3 10h18M5 10V7l7-4 7 4v3m-12 0v8m5-8v8m5-8v8M3 21h18" /></>,
    settings: <><circle cx="12" cy="12" r="3" /><path d="m19 13 1.4 1.1-1.4 2.4-1.8-.5a7 7 0 0 1-1.6.9l-.4 1.8h-2.8l-.4-1.8a7 7 0 0 1-1.6-.9l-1.8.5-1.4-2.4L5 13a7 7 0 0 1 0-2l-1.4-1.1L5 7.5l1.8.5a7 7 0 0 1 1.6-.9l.4-1.8h2.8l.4 1.8a7 7 0 0 1 1.6.9l1.8-.5 1.4 2.4L19 11a7 7 0 0 1 0 2Z" /></>,
  };
  return <svg className="nav-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true">{shapes[type]}</svg>;
}

function Login({ onLogin }) {
  const [registering, setRegistering] = useState(false);
  const [message, setMessage] = useState("");

  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const username = form.get("username");
    const password = form.get("password");
    setMessage("");
    try {
      if (registering) {
        await api("/auth/register", null, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, email: form.get("email"), password }),
        });
      }
      const token = await api("/auth/token", null, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ username, password }),
      });
      onLogin(token.access_token);
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <main className="login-page">
      <section className="login-story" aria-label="Fraud Monitor">
        <div className="login-story__top"><BrandMark /><span>Fraud Monitor</span></div>
        <div className="login-story__copy">
          <p className="eyebrow eyebrow--light">Card risk operations</p>
          <h1>Clarity when every transaction counts.</h1>
          <p>One workspace to follow activity, understand model coverage, and keep your team in control.</p>
        </div>
        <div className="story-signal" aria-hidden="true">
          <span /><span /><span /><span /><span /><span /><span /><span /><span /><span /><span /><span />
        </div>
        <p className="login-story__foot">Secure access for fraud operations teams</p>
      </section>

      <section className="login-panel">
        <div className="login-panel__inner">
          <p className="eyebrow">WELCOME BACK</p>
          <h2>{registering ? "Create your account" : "Sign in to your workspace"}</h2>
          <p className="login-intro">{registering ? "Set up an analyst account to get started." : "Enter your details to continue to Fraud Monitor."}</p>
          <form onSubmit={submit} className="login-form">
            <label htmlFor="username">Username<input id="username" name="username" autoComplete="username" required minLength="3" /></label>
            {registering && <label htmlFor="email">Work email<input id="email" name="email" type="email" autoComplete="email" required /></label>}
            <label htmlFor="password">Password<input id="password" name="password" type="password" autoComplete={registering ? "new-password" : "current-password"} required minLength="12" /></label>
            {message && <p className="form-error" role="alert">{message}</p>}
            <button className="button button--primary login-submit" type="submit">
              {registering ? "Create account" : "Sign in"}<ArrowIcon />
            </button>
          </form>
          <p className="login-switch">
            {registering ? "Already have an account?" : "New to Fraud Monitor?"}{" "}
            <button className="link-button" onClick={() => { setRegistering(!registering); setMessage(""); }}>
              {registering ? "Sign in" : "Create an analyst account"}
            </button>
          </p>
        </div>
        <p className="login-panel__foot">Transaction data is protected with secure, role-based access.</p>
      </section>
    </main>
  );
}

const metrics = [
  { key: "total_transactions", label: "Transactions", detail: "Stored events", icon: "activity", tone: "teal" },
  { key: "labeled_transactions", label: "Labeled records", detail: "Ground truth available", icon: "tag", tone: "blue" },
  { key: "actual_fraud_count", label: "Known fraud", detail: "Source label: fraud", icon: "shield", tone: "rose" },
  { key: "classified_transactions", label: "Model classified", detail: "Prediction available", icon: "spark", tone: "green" },
];

function MetricIcon({ type }) {
  const paths = {
    activity: <><path d="M3 12h4l2.2-6 4.2 12 2.1-6H21" /></>,
    tag: <><path d="M20 13 13 20l-9-9V4h7l9 9Z" /><circle cx="8" cy="8" r="1" /></>,
    shield: <><path d="M12 3 19 6v5c0 4.4-2.7 7.7-7 9-4.3-1.3-7-4.6-7-9V6l7-3Z" /><path d="m9 12 2 2 4-4" /></>,
    spark: <><path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z" /><path d="m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z" /></>,
  };
  return <svg className="metric-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true">{paths[type]}</svg>;
}

function Metric({ metric, value, index }) {
  return (
    <article className={`metric-card metric-card--${metric.tone}`} style={{ "--metric-index": index }}>
      <div className="metric-card__head"><span>{metric.label}</span><span className="metric-card__icon"><MetricIcon type={metric.icon} /></span></div>
      <strong>{value == null ? "—" : Number(value).toLocaleString()}</strong>
      <span className="metric-card__detail">{metric.detail}</span>
    </article>
  );
}

function LabelPill({ fraud }) {
  if (fraud == null) return <span className="status-pill status-pill--neutral"><i />Unlabeled</span>;
  return fraud
    ? <span className="status-pill status-pill--danger"><i />Fraud</span>
    : <span className="status-pill status-pill--safe"><i />Legitimate</span>;
}

function Prediction({ fraud }) {
  if (fraud == null) return <span className="prediction prediction--pending"><span className="prediction-dot" />Pending</span>;
  return <span className={`prediction ${fraud ? "prediction--risk" : "prediction--clear"}`}><span className="prediction-dot" />{fraud ? "Fraud" : "Legitimate"}</span>;
}

function DecisionPill({ row }) {
  if (!row.decision) return <Prediction fraud={row.is_fraud} />;
  const reason = row.decision_reason || row.decision;
  return <span className={`decision-pill decision-pill--${row.decision}`} title={reason}><i />{row.decision}</span>;
}

function formatTime(row) {
  if (row.transaction_time) {
    const date = new Date(row.transaction_time);
    if (!Number.isNaN(date.getTime())) {
      return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
    }
  }
  if (row.relative_time_seconds != null) return `${Number(row.relative_time_seconds).toLocaleString()} sec`;
  return "—";
}

function toLocalDateTimeValue(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const offset = date.getTimezoneOffset() * 60_000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 16);
}

function TimeSeries({ points }) {
  if (!points.length) {
    return <div className="chart-empty">No timestamped transactions are available yet.</div>;
  }
  const width = 720;
  const height = 190;
  const top = 14;
  const baseline = 150;
  const chartHeight = baseline - top;
  const max = Math.max(1, ...points.map((point) => point.transaction_count));
  const step = points.length > 1 ? width / (points.length - 1) : 0;
  const coordinates = points.map((point, index) => ({
    x: points.length === 1 ? width / 2 : index * step,
    y: baseline - (point.transaction_count / max) * chartHeight,
    point,
  }));
  const line = coordinates.map(({ x, y }, index) => `${index ? "L" : "M"}${x},${y}`).join(" ");
  const area = `${line} L${coordinates.at(-1).x},${baseline} L${coordinates[0].x},${baseline} Z`;
  const labelIndexes = new Set([0, Math.floor((points.length - 1) / 2), points.length - 1]);
  return (
    <div className="chart-wrap">
      <svg className="activity-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Hourly transaction volume over the most recent 24 hours in the available data">
        {[0, 1, 2].map((lineIndex) => {
          const y = top + (chartHeight / 2) * lineIndex;
          return <line key={lineIndex} x1="0" x2={width} y1={y} y2={y} className="chart-grid" />;
        })}
        <path d={area} className="chart-area" />
        <path d={line} className="chart-line" />
        {coordinates.map(({ x, y, point }, index) => <g key={point.hour}>
          <title>{new Date(point.hour).toLocaleString()}: {point.transaction_count} transactions, {point.actual_fraud_count} source-labeled fraud, {point.predicted_fraud_count} predicted fraud</title>
          <circle cx={x} cy={y} r="3" className="chart-point" />
          {labelIndexes.has(index) && <text x={x} y="177" textAnchor={index === 0 ? "start" : index === points.length - 1 ? "end" : "middle"} className="chart-label">{new Date(point.hour).toLocaleTimeString([], { hour: "numeric" })}</text>}
        </g>)}
      </svg>
      <div className="chart-legend"><span><i className="chart-legend__volume" />Transactions</span><span>Hover for label and prediction counts</span></div>
    </div>
  );
}

function ModelPanel({ report, error }) {
  if (error) return <div className="error-banner" role="alert"><span className="error-banner__icon">!</span><p>{error}</p></div>;
  if (!report) return <div className="loading-state"><span className="loading-spinner" />Loading held-out model results…</div>;
  const metrics = report.metrics;
  const [trueNegative, falsePositive, falseNegative, truePositive] = metrics.confusion_matrix_tn_fp_fn_tp;
  return (
    <div className="model-layout">
      <section className="model-overview">
        <div><p className="eyebrow">HELD-OUT TEST SET</p><h2>Model performance</h2><p>Measured on transactions held out from training and threshold selection.</p></div>
        <div className="model-threshold"><span>Operating threshold</span><strong>{Number(report.threshold_selection.threshold).toFixed(4)}</strong><small>Selected on validation data</small></div>
      </section>
      <section className="model-metrics" aria-label="Held-out model metrics">
        {[ ["Precision", metrics.fraud_precision], ["Recall", metrics.fraud_recall], ["F1 score", metrics.fraud_f1], ["Average precision", metrics.average_precision] ].map(([label, value]) => <article className="model-metric" key={label}><span>{label}</span><strong>{(value * 100).toFixed(1)}<small>%</small></strong></article>)}
      </section>
      <section className="confusion-card">
        <div className="section-title"><div><p className="eyebrow">TEST RESULTS</p><h3>Confusion matrix</h3></div><span className="row-count">{Number(report.split.test_rows).toLocaleString()} records</span></div>
        <div className="matrix-wrap"><table className="confusion-matrix"><caption className="visually-hidden">Actual and predicted fraud confusion matrix</caption><thead><tr><th scope="col">Actual / Predicted</th><th scope="col">Legitimate</th><th scope="col">Fraud</th></tr></thead><tbody><tr><th scope="row">Legitimate</th><td><strong>{trueNegative.toLocaleString()}</strong><span>True negatives</span></td><td><strong>{falsePositive.toLocaleString()}</strong><span>False positives</span></td></tr><tr><th scope="row">Fraud</th><td><strong>{falseNegative.toLocaleString()}</strong><span>Missed fraud</span></td><td><strong>{truePositive.toLocaleString()}</strong><span>Detected fraud</span></td></tr></tbody></table></div>
        <p className="model-footnote">{report.model}. The ULB dataset has anonymized features and no card identifiers; these results do not establish performance on real bank traffic.</p>
      </section>
    </div>
  );
}

function DemoBank({ token }) {
  const [profiles, setProfiles] = useState([]);
  const [profileLabel, setProfileLabel] = useState("Everyday");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    api("/demo/profiles", token).then(setProfiles).catch((requestError) => setError(requestError.message));
  }, [token]);
  const activeProfile = profiles.find((profile) => profile.label === profileLabel);

  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const profile = profiles.find((item) => item.label === form.get("profile"));
    if (!profile) return;
    setSending(true);
    setError("");
    setResult(null);
    try {
      const submitted = await api("/transactions", token, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          account_id: `demo-${profile.label.toLowerCase()}`,
          card_id: profile.card_id,
          amount: Number(form.get("amount")),
          merchant: form.get("merchant"),
          merchant_category: form.get("category"),
          country_code: form.get("country"),
        }),
      });
      setResult(submitted);
      event.currentTarget.reset();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSending(false);
    }
  }

  return (
    <section className="bank-page">
      <div className="bank-scene">
        <div className="bank-scene__top"><span>PRIVATE CLIENT BANKING</span><span>DEMO ENVIRONMENT · NO REAL MONEY</span></div>
        <div className="bank-scene__hero"><p className="eyebrow eyebrow--light">AURORA PRIVATE BANK · DIGITAL BRANCH</p><h2>Move with<br />confidence.</h2><p>Experience a payment from the customer side. Every demo transaction enters the same Kafka stream monitored by the fraud team.</p><span className="bank-scene__seal">A<span>✳</span>P</span></div>
        <div className="bank-scene__floor"><div><span>SECURE BY DESIGN</span><strong>Banking, with clarity.</strong></div><div className="bank-scene__columns"><i /><i /><i /></div><div className="bank-scene__floorline" /></div>
      </div>
      <div className="bank-workspace">
        <div className="bank-workspace__heading"><div><p className="eyebrow">SIMULATED CUSTOMER SESSION</p><h2>Make a payment</h2><p>Use a demo profile token. Card numbers and other payment credentials are never requested.</p></div><span className="demo-chip"><i />Sandbox</span></div>
        <div className="wallet-card"><div className="wallet-card__top"><span>AP <i>✳</i></span><span className="wallet-card__signal">◔ ))</span></div><div className="wallet-card__name">{profileLabel} account</div><div className="wallet-card__bottom"><span>DEMO TOKEN · {activeProfile ? activeProfile.card_id.slice(-6).toUpperCase() : "••••••"}</span><span>EUR</span></div></div>
        <form className="bank-payment" onSubmit={submit}>
          <label>Pay from<select name="profile" required value={profileLabel} onChange={(event) => setProfileLabel(event.target.value)} disabled={!profiles.length}><option value="Everyday">Everyday account</option><option value="Travel">Travel account</option><option value="Online">Online account</option></select></label>
          <label>Payment amount<div className="money-input"><span>€</span><input name="amount" type="number" min="0.01" max="100000" step="0.01" placeholder="0.00" required /></div></label>
          <label>Merchant<input name="merchant" maxLength="120" placeholder="e.g. Northline Market" required /></label>
          <div className="bank-payment__row"><label>Category<select name="category"><option>Retail</option><option>Travel</option><option>Dining</option><option>Digital services</option><option>Fuel</option></select></label><label>Country<select name="country"><option value="GB">United Kingdom</option><option value="AL">Albania</option><option value="DE">Germany</option><option value="FR">France</option><option value="US">United States</option></select></label></div>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="button button--primary bank-submit" disabled={sending || !profiles.length}>{sending ? "Sending to bank…" : "Send payment"}<ArrowIcon /></button>
        </form>
        {result && <div className="bank-receipt" role="status"><span className="bank-receipt__check">✓</span><div><strong>Payment received by the bank</strong><p>Transaction <code>{result.event_id.slice(0, 8)}</code> is moving through validation and fraud processing.</p><small>Model decision appears in the monitor when the required anonymized dataset features are present.</small></div></div>}
        <div className="bank-privacy"><span>◈</span><p><strong>Your demo stays private.</strong> Only a pseudonymous card token is sent. No card number, CVV, expiry date, or account details are stored.</p></div>
      </div>
    </section>
  );
}

function CardControls({ token }) {
  const [profiles, setProfiles] = useState([]);
  const [reports, setReports] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const refresh = useCallback(async () => {
    const [nextProfiles, nextReports] = await Promise.all([
      api("/demo/profiles", token),
      api("/cards/blocklist", token),
    ]);
    setProfiles(nextProfiles);
    setReports(nextReports);
  }, [token]);
  useEffect(() => { refresh().catch((requestError) => setError(requestError.message)); }, [refresh]);

  async function report(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const profile = profiles.find((item) => item.label === form.get("profile"));
    if (!profile) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await api("/cards/report", token, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ card_id: profile.card_id, reason: form.get("reason"), note: form.get("note") || null }),
      });
      setMessage(`${profile.label} profile reported. New transactions will be blocked by the card rule.`);
      await refresh();
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  async function resolve(cardId) {
    setBusy(true);
    setError("");
    try { await api(`/cards/${cardId}`, token, { method: "PATCH" }); await refresh(); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  return <section className="cards-workspace"><div className="cards-intro"><div><p className="eyebrow">CARD PROTECTION</p><h2>Card controls</h2><p>Report a demo card and stop its next transaction before the model runs. Only pseudonymous tokens appear here.</p></div><span className="cards-total"><span className="cards-total__icon"><NavIcon type="cards" /></span><strong>{reports.length}</strong><small>active reports</small></span></div>
    <div className="card-profiles" aria-label="Demo card profile status">{profiles.map((profile) => { const blocked = reports.some((item) => item.card_id === profile.card_id); return <article className={`card-profile${blocked ? " card-profile--blocked" : ""}`} key={profile.card_id}><span className="card-profile__brand">AP <i>✳</i></span><strong>{profile.label}</strong><code>TOKEN · {profile.card_id.slice(-6).toUpperCase()}</code><span className="card-profile__state"><i />{blocked ? "Reported" : "Clear"}</span></article>; })}</div>
    <div className="cards-grid"><form className="card-report-form" onSubmit={report}><div className="card-form__title"><span className="card-form__icon"><NavIcon type="alerts" /></span><div><p className="eyebrow">NEW REPORT</p><h3>Report card status</h3></div></div><label>Card profile<select name="profile" required defaultValue="">{profiles.map((profile) => { const blocked = reports.some((item) => item.card_id === profile.card_id); return <option key={profile.card_id} value={profile.label} disabled={blocked}>{profile.label} demo profile{blocked ? " · already reported" : ""}</option>; })}<option value="" disabled>Select a card profile</option></select></label><label>Report reason<select name="reason"><option value="stolen">Stolen</option><option value="lost">Lost</option><option value="compromised">Compromised</option></select></label><label>Analyst note <span className="optional-label">optional</span><textarea name="note" maxLength="300" rows="3" placeholder="Short context for the team" /></label>{error && <p className="form-error" role="alert">{error}</p>}{message && <p className="card-success" role="status">{message}</p>}<button className="button button--primary" disabled={busy || !profiles.length}>{busy ? "Saving…" : "Add card report"}</button></form>
      <div className="reported-list"><div className="section-title"><div><p className="eyebrow">ACTIVE BLOCKLIST</p><h3>Current reports</h3></div><span className="row-count">{reports.length} cards</span></div>{reports.length ? reports.map((item) => <article className="reported-card" key={item.id}><span className="reported-card__icon">⌑</span><div className="reported-card__body"><strong>{profiles.find((profile) => profile.card_id === item.card_id)?.label ?? "Demo card"} profile</strong><span>{item.report_reason} · {new Date(item.reported_at).toLocaleString()}</span><code>{item.card_id.slice(0, 17)}…</code></div><button className="resolve-button" disabled={busy} onClick={() => resolve(item.card_id)}>Resolve</button></article>) : <div className="empty-state"><strong>No active card reports</strong><p>Reported demo profiles will appear here.</p></div>}</div>
    </div>
  </section>;
}

function AlertQueue({ token }) {
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [decisionFilter, setDecisionFilter] = useState("all");
  const load = useCallback(() => api("/alerts?limit=100", token).then((response) => setAlerts(response.items)), [token]);
  useEffect(() => { load().catch((requestError) => setError(requestError.message)); }, [load]);
  const visibleAlerts = decisionFilter === "all" ? alerts : alerts.filter((item) => item.decision === decisionFilter);
  async function review(item, outcome) {
    setBusy(item.event_id);
    setError("");
    try {
      await api(`/alerts/${item.event_id}`, token, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ outcome }) });
      await load();
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(""); }
  }
  return <section className="alert-workspace">
    <div className="alert-summary"><div><span className="alert-summary__icon"><NavIcon type="alerts" /></span><div><strong>{alerts.length}</strong><span>Open alerts</span></div></div><p>Review model escalations and card-rule blocks. Mark each outcome to keep the queue current.</p><button className="button button--secondary" onClick={() => load()}>↻ <span>Refresh queue</span></button></div>
    {error && <div className="error-banner" role="alert"><span className="error-banner__icon">!</span><p>{error}</p></div>}
    <section className="table-card alert-queue"><div className="alert-queue__head"><div><p className="eyebrow">LIVE REVIEW QUEUE</p><h2>Needs a decision</h2></div><div className="alert-filter" role="group" aria-label="Filter alerts by decision">{[["all", "All alerts"], ["review", "Review"], ["block", "Blocked"]].map(([value, label]) => <button key={value} aria-pressed={decisionFilter === value} onClick={() => setDecisionFilter(value)}>{label}<span>{value === "all" ? alerts.length : alerts.filter((item) => item.decision === value).length}</span></button>)}</div></div>
      {visibleAlerts.length ? <div className="alert-list">{visibleAlerts.map((item) => <article className={`alert-row alert-row--${item.decision}`} key={item.event_id}><span className={`alert-row__symbol alert-row__symbol--${item.decision}`}>{item.decision === "block" ? "!" : "↗"}</span><div className="alert-row__main"><div><strong>{item.merchant || "Unknown merchant"}</strong><DecisionPill row={item} /></div><p>{item.decision_reason || "Model score crossed the review threshold"}</p><small><span>{item.event_id.slice(0, 8)}</span><i />{formatTime(item)}<i />{item.card_id ? `Card ${item.card_id.slice(5, 15)}…` : "No card token"}</small></div><div className="alert-row__amount"><span>Amount</span><strong>€{Number(item.amount).toFixed(2)}</strong></div><div className="alert-actions"><button className="alert-action--confirm" disabled={busy === item.event_id} onClick={() => review(item, "confirmed_fraud")}><span>✓</span>Confirm fraud</button><button className="alert-action--false" disabled={busy === item.event_id} onClick={() => review(item, "false_positive")}><span>↗</span>False positive</button></div></article>)}</div> : <div className="empty-state"><span className="empty-state__mark">✓</span><strong>{alerts.length ? "No alerts in this view" : "Queue is clear"}</strong><p>{alerts.length ? "Choose another alert filter to see more items." : "New review and block decisions will appear here."}</p></div>}
    </section>
  </section>;
}

function ThresholdSettings({ token }) {
  const [values, setValues] = useState(null);
  const [users, setUsers] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const refreshUsers = useCallback(() => api("/settings/users", token).then(setUsers), [token]);
  useEffect(() => {
    api("/settings/thresholds", token).then(setValues).catch((requestError) => setError(requestError.message));
    refreshUsers().catch((requestError) => setError(requestError.message));
  }, [refreshUsers, token]);
  async function save(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaving(true); setMessage(""); setError("");
    try {
      const updated = await api("/settings/thresholds", token, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ review_threshold: Number(form.get("review_threshold")), block_threshold: Number(form.get("block_threshold")) }),
      });
      setValues(updated); setMessage("Decision thresholds saved. New transactions use these values.");
    } catch (requestError) { setError(requestError.message); }
    finally { setSaving(false); }
  }
  async function changeRole(person) {
    try {
      await api(`/settings/users/${person.uuid}`, token, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ role: person.role === "admin" ? "analyst" : "admin" }) });
      await refreshUsers();
    } catch (requestError) { setError(requestError.message); }
  }
  return <section className="threshold-panel"><div><p className="eyebrow">ADMINISTRATOR SETTINGS</p><h2>Decision thresholds</h2><p>Scores below review are approved. Scores at or above review enter the alert queue. Scores at or above block are blocked.</p></div>{values && <form onSubmit={save} className="threshold-form"><label>Review threshold <input name="review_threshold" type="number" min="0" max="0.999999" step="0.000001" defaultValue={values.review_threshold} required /><small>Score at which analysts are alerted</small></label><label>Block threshold <input name="block_threshold" type="number" min="0.000001" max="1" step="0.000001" defaultValue={values.block_threshold} required /><small>Score at which the transaction is blocked</small></label>{error && <p className="form-error" role="alert">{error}</p>}{message && <p className="card-success" role="status">{message}</p>}<button className="button button--primary" disabled={saving}>{saving ? "Saving…" : "Save thresholds"}</button></form>}<div className="user-admin"><div className="section-title"><div><p className="eyebrow">ACCESS</p><h3>Team accounts</h3></div><span className="row-count">{users.length} users</span></div>{users.map((person) => <div className="user-admin__row" key={person.uuid}><div><strong>{person.username}</strong><span>{person.email}</span></div><span className={`role-tag role-tag--${person.role}`}>{person.role}</span><button className="resolve-button" onClick={() => changeRole(person)}>{person.role === "admin" ? "Make analyst" : "Make admin"}</button></div>)}</div></section>;
}

function TransactionDetails({ transaction, loading, error, onClose }) {
  return (
    <div className="drawer-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section className="detail-drawer" role="dialog" aria-modal="true" aria-labelledby="detail-heading">
        <div className="detail-heading"><div><p className="eyebrow">TRANSACTION RECORD</p><h2 id="detail-heading">Transaction details</h2></div><button className="icon-button" onClick={onClose} aria-label="Close transaction details">×</button></div>
        {loading && <div className="loading-state"><span className="loading-spinner" />Loading transaction…</div>}
        {error && <p className="form-error" role="alert">{error}</p>}
        {transaction && <>
          <div className="detail-amount"><span>Amount</span><strong>{Number(transaction.amount).toFixed(2)}</strong><span className="time-cell">{formatTime(transaction)}</span></div>
          <dl className="detail-list">
            <div><dt>Transaction ID</dt><dd className="detail-id">{transaction.event_id}</dd></div>
            <div><dt>Account token</dt><dd>{transaction.account_id || "Not available"}</dd></div>
            <div><dt>Card token</dt><dd>{transaction.card_id || "Not available"}</dd></div>
            <div><dt>Merchant</dt><dd>{transaction.merchant || "Not available"}</dd></div>
            <div><dt>Decision</dt><dd><DecisionPill row={transaction} /></dd></div>
            <div><dt>Why</dt><dd>{transaction.decision_reason || (transaction.fraud_score == null ? "No model score: anonymized feature vector unavailable" : `Model score ${Number(transaction.fraud_score).toFixed(4)}`)}</dd></div>
            <div><dt>Source label</dt><dd><LabelPill fraud={transaction.actual_is_fraud} /></dd></div>
            <div><dt>Model prediction</dt><dd><Prediction fraud={transaction.is_fraud} /></dd></div>
            <div><dt>Model features</dt><dd>{transaction.features ? `${Object.keys(transaction.features).length} anonymized features` : "Not available"}</dd></div>
          </dl>
          <p className="detail-note">The source label is historical ground truth. It is not used as a model input.</p>
        </>}
      </section>
    </div>
  );
}

function Dashboard({ token, onLogout }) {
  const [summary, setSummary] = useState(null);
  const [timeseries, setTimeseries] = useState([]);
  const [report, setReport] = useState(null);
  const [reportError, setReportError] = useState("");
  const [pageData, setPageData] = useState({ items: [], total: 0, limit: 20, offset: 0 });
  const [page, setPage] = useState(0);
  const [activeTab, setActiveTab] = useState("overview");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [rowsLoading, setRowsLoading] = useState(true);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [selectedTransaction, setSelectedTransaction] = useState(null);
  const [detailError, setDetailError] = useState("");
  const [detailLoading, setDetailLoading] = useState(false);
  const [appliedFilters, setAppliedFilters] = useState({});
  const [userRole, setUserRole] = useState("analyst");

  const refreshOverview = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setLoading(true);
    setError("");
    try {
      const [nextSummary, nextTimeseries] = await Promise.all([
        api("/stats/summary", token),
        api("/stats/timeseries?hours=24", token),
      ]);
      setSummary(nextSummary);
      setTimeseries(nextTimeseries);
      setLastUpdated(new Date());
    } catch (requestError) {
      if (requestError.message === "Invalid or expired token") onLogout();
      else setError(requestError.message);
    } finally {
      if (!silent) setLoading(false);
    }
  }, [onLogout, token]);

  const loadTransactions = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setRowsLoading(true);
    const query = new URLSearchParams({ limit: "20", offset: String(page * 20) });
    for (const [key, value] of Object.entries(appliedFilters)) {
      if (value !== "") query.set(key, value);
    }
    try {
      const nextPage = await api(`/transactions?${query}`, token);
      setPageData(nextPage);
    } catch (requestError) {
      if (requestError.message === "Invalid or expired token") onLogout();
      else setError(requestError.message);
    } finally {
      if (!silent) setRowsLoading(false);
    }
  }, [appliedFilters, onLogout, page, token]);

  useEffect(() => {
    api("/auth/me", token).then((user) => setUserRole(user.role || "analyst")).catch(() => {});
    refreshOverview();
    loadTransactions();
    api("/model/performance", token).then(setReport).catch((requestError) => setReportError(requestError.message));
  }, [loadTransactions, refreshOverview, token]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (!document.hidden) {
        refreshOverview({ silent: true });
        loadTransactions({ silent: true });
      }
    }, 15000);
    return () => window.clearInterval(timer);
  }, [loadTransactions, refreshOverview]);

  useEffect(() => {
    if (!selectedId) return;
    setDetailLoading(true);
    setDetailError("");
    api(`/transactions/${selectedId}`, token)
      .then(setSelectedTransaction)
      .catch((requestError) => setDetailError(requestError.message))
      .finally(() => setDetailLoading(false));
  }, [selectedId, token]);

  function applyFilters(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const next = {};
    const label = form.get("label");
    if (label !== "all") next.actual_is_fraud = label === "fraud" ? "true" : "false";
    const minimum = form.get("min_amount");
    const maximum = form.get("max_amount");
    const start = form.get("start_time");
    const end = form.get("end_time");
    if (minimum) next.min_amount = minimum;
    if (maximum) next.max_amount = maximum;
    if (start) next.start_time = new Date(start).toISOString();
    if (end) next.end_time = new Date(end).toISOString();
    setPage(0);
    setAppliedFilters(next);
  }

  const maxPage = Math.max(0, Math.ceil(pageData.total / 20) - 1);

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#overview" aria-label="Fraud Monitor overview"><BrandMark compact /><span className="brand__wordmark">Fraud<span>Monitor</span></span></a>
        <nav className="app-nav" aria-label="Main navigation">
          <span className="nav-caption">WORKSPACE</span>
          {[ ["overview", "Overview"], ["transactions", "Transactions"], ["alerts", "Alerts"] ].map(([id, label]) => <button key={id} className={activeTab === id ? "app-nav__item is-active" : "app-nav__item"} aria-current={activeTab === id ? "page" : undefined} onClick={() => setActiveTab(id)}><NavIcon type={id} /><span>{label}</span>{id === "alerts" && <span className="nav-item__hint">Review</span>}</button>)}
          <span className="nav-caption nav-caption--secondary">TOOLS</span>
          {[ ["model", "Model quality"], ["cards", "Card protection"], ["demo", "Demo bank"], ...(userRole === "admin" ? [["settings", "Settings"]] : []) ].map(([id, label]) => <button key={id} className={activeTab === id ? "app-nav__item is-active" : "app-nav__item"} aria-current={activeTab === id ? "page" : undefined} onClick={() => setActiveTab(id)}><NavIcon type={id} /><span>{label}</span></button>)}
        </nav>
        <div className="topbar__right">
          <div className={`connection-state${error ? " connection-state--error" : ""}`} aria-live="polite"><span className="connection-state__dot" /><span>{error ? "Connection issue" : "Stream connected"}</span></div>
          <span className="topbar__divider" />
          <div className="sidebar-user"><span className="sidebar-user__avatar">{userRole === "admin" ? "A" : "F"}</span><div><strong>{userRole === "admin" ? "Administrator" : "Fraud analyst"}</strong><small>Operations workspace</small></div><button className="signout-button" onClick={onLogout} aria-label="Sign out"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M10 5H5v14h5m5-3 4-4-4-4m4 4H9" /></svg></button></div>
        </div>
      </header>

      <main id="overview" className={activeTab === "demo" ? "dashboard dashboard--demo" : "dashboard"}>
        {!["demo", "cards"].includes(activeTab) && <section className="page-heading">
          <div><p className="eyebrow">{activeTab === "overview" ? "OVERVIEW" : activeTab === "transactions" ? "MONITOR" : activeTab === "alerts" ? "TRIAGE" : activeTab === "settings" ? "ADMIN" : "MODEL QUALITY"}</p><h1>{activeTab === "overview" ? "Fraud operations" : activeTab === "transactions" ? "Transaction monitor" : activeTab === "alerts" ? "Alert review" : activeTab === "settings" ? "Risk settings" : "Model performance"}</h1><p className="page-heading__subtitle">{activeTab === "overview" ? "A live view of transaction activity and model coverage." : activeTab === "transactions" ? "Filter, review, and inspect transaction records." : activeTab === "alerts" ? "Record analyst outcomes for flagged and blocked payments." : activeTab === "settings" ? "Tune when transactions are escalated or blocked." : "Held-out evaluation results from the current model artifact."}</p></div>
          <button className="button button--secondary" onClick={() => { refreshOverview(); loadTransactions(); }} disabled={loading || rowsLoading}><svg className={loading || rowsLoading ? "spin" : ""} viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="M16.5 9a6.5 6.5 0 0 0-11.2-3L3.5 8m0-4v4h4m-4 3a6.5 6.5 0 0 0 11.2 3l1.8-2m0 4v-4h-4" /></svg>{loading || rowsLoading ? "Refreshing" : "Refresh data"}</button>
        </section>}
        {error && <div className="error-banner" role="alert"><span className="error-banner__icon">!</span><p>{error}</p><button onClick={() => { refreshOverview(); loadTransactions(); }}>Try again</button></div>}

        {activeTab === "overview" && <>
          <section className="metrics" aria-label="Transaction summary">{metrics.map((metric, index) => <Metric key={metric.key} metric={metric} value={summary?.[metric.key]} index={index} />)}</section>
          <section className="overview-grid">
            <article className="activity-card"><div className="section-title"><div><p className="eyebrow">RECENT ACTIVITY</p><h2>Transaction volume</h2></div><span className="chart-range">24 hourly buckets</span></div><TimeSeries points={timeseries} /></article>
            <article className="coverage-card"><p className="eyebrow">DATA COVERAGE</p><h2>What the numbers mean</h2><div className="coverage-stat"><span>Source-labeled fraud</span><strong>{summary?.labeled_transactions ? `${((summary.actual_fraud_count / summary.labeled_transactions) * 100).toFixed(2)}%` : "—"}</strong></div><p>Fraud rate uses records with a known dataset label. It does not describe unlabeled analyst submissions.</p><div className="coverage-stat"><span>Model coverage</span><strong>{summary?.total_transactions ? `${((summary.classified_transactions / summary.total_transactions) * 100).toFixed(1)}%` : "—"}</strong></div><p>Coverage counts records with a model prediction available.</p></article>
          </section>
          <section className="table-card" aria-labelledby="recent-heading"><div className="table-heading"><div className="table-heading__title"><div><p className="eyebrow">LATEST EVENTS</p><h2 id="recent-heading">Recent transactions</h2></div><span className="row-count">{pageData.total.toLocaleString()} total</span></div><button className="link-button" onClick={() => setActiveTab("transactions")}>Open monitor <ArrowIcon /></button></div><TransactionTable rows={pageData.items.slice(0, 8)} loading={rowsLoading} onSelect={setSelectedId} compact /></section>
        </>}

        {activeTab === "transactions" && <>
          <form className="filter-panel" onSubmit={applyFilters}>
            <label>Source label<select name="label" defaultValue={appliedFilters.actual_is_fraud === "true" ? "fraud" : appliedFilters.actual_is_fraud === "false" ? "legitimate" : "all"}><option value="all">All labels</option><option value="fraud">Fraud</option><option value="legitimate">Legitimate</option></select></label>
            <label>Min amount<input name="min_amount" type="number" min="0" step="0.01" defaultValue={appliedFilters.min_amount ?? ""} placeholder="Any" /></label>
            <label>Max amount<input name="max_amount" type="number" min="0" step="0.01" defaultValue={appliedFilters.max_amount ?? ""} placeholder="Any" /></label>
            <label>From<input name="start_time" type="datetime-local" defaultValue={toLocalDateTimeValue(appliedFilters.start_time)} /></label>
            <label>To<input name="end_time" type="datetime-local" defaultValue={toLocalDateTimeValue(appliedFilters.end_time)} /></label>
            <div className="filter-actions"><button className="button button--primary" type="submit">Apply filters</button><button className="filter-reset" type="reset" onClick={() => { setAppliedFilters({}); setPage(0); }}>Clear</button></div>
          </form>
          <section className="table-card" aria-labelledby="monitor-heading"><div className="table-heading"><div className="table-heading__title"><div><p className="eyebrow">TRANSACTION STREAM</p><h2 id="monitor-heading">All transactions</h2></div><span className="row-count">{pageData.total.toLocaleString()} records</span></div><span className="table-caption">Select a row to inspect the full event record.</span></div><TransactionTable rows={pageData.items} loading={rowsLoading} onSelect={setSelectedId} /><div className="pagination"><span>Showing {pageData.total ? pageData.offset + 1 : 0}–{Math.min(pageData.offset + pageData.items.length, pageData.total)} of {pageData.total.toLocaleString()}</span><div><button className="pagination-button" onClick={() => setPage((value) => Math.max(0, value - 1))} disabled={page === 0 || rowsLoading}>Previous</button><span className="pagination-current">Page {page + 1} of {maxPage + 1}</span><button className="pagination-button" onClick={() => setPage((value) => Math.min(maxPage, value + 1))} disabled={page >= maxPage || rowsLoading}>Next</button></div></div></section>
        </>}

        {activeTab === "model" && <ModelPanel report={report} error={reportError} />}
        {activeTab === "alerts" && <AlertQueue token={token} />}
        {activeTab === "cards" && <CardControls token={token} />}
        {activeTab === "demo" && <DemoBank token={token} />}
        {activeTab === "settings" && userRole === "admin" && <ThresholdSettings token={token} />}

        {activeTab !== "demo" && <><aside className="data-note"><span className="data-note__icon"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 11v5m0-8h.01" /></svg></span><p><strong>Data integrity</strong> Source labels are historical ground truth. Model predictions are separate and appear only when all required features are present.</p></aside>
        <p className="table-refresh-note"><span className="footer-status-dot" />Updates automatically every 15 seconds{lastUpdated && ` · Last updated ${lastUpdated.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}`}</p></>}
      </main>
      {selectedId && <TransactionDetails transaction={selectedTransaction} loading={detailLoading} error={detailError} onClose={() => { setSelectedId(null); setSelectedTransaction(null); }} />}
    </div>
  );
}

function TransactionTable({ rows, loading, onSelect, compact = false }) {
  return <div className="table-scroll"><table><caption className="visually-hidden">Transactions with source labels and model decisions</caption><thead><tr><th scope="col">Transaction</th><th scope="col">Time</th><th scope="col">Account</th><th scope="col">Merchant</th><th scope="col" className="numeric">Amount</th><th scope="col">Source label</th><th scope="col">Decision</th></tr></thead><tbody>{rows.map((row) => <tr key={row.event_id} className="clickable-row" onClick={() => onSelect(row.event_id)} tabIndex="0" onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelect(row.event_id); } }}><td><span className="transaction-id">{row.event_id.slice(0, 8)}</span></td><td className="time-cell">{formatTime(row)}</td><td>{row.account_id || "—"}</td><td>{row.merchant || "—"}</td><td className="numeric amount-cell">{Number(row.amount).toFixed(2)}</td><td><LabelPill fraud={row.actual_is_fraud} /></td><td><DecisionPill row={row} /></td></tr>)}</tbody></table>{!loading && rows.length === 0 && <div className="empty-state"><span className="empty-state__mark">⌕</span><strong>No transactions found</strong><p>Try widening the filters or check back after new activity arrives.</p></div>}{loading && rows.length === 0 && <div className="loading-state"><span className="loading-spinner" />Loading transaction activity…</div>}</div>;
}

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem("access_token"));
  const login = (value) => { sessionStorage.setItem("access_token", value); setToken(value); };
  const logout = () => { sessionStorage.removeItem("access_token"); setToken(null); };
  return token ? <Dashboard token={token} onLogout={logout} /> : <Login onLogin={login} />;
}
