import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Risk = { user: number; permission: number; score: number; peer_share: number; popularity: number };
type Review = {
  id: string; dataset: string; user: number; permission: number; source: string;
  advice: { recommendation: string; explanation: string };
  decision?: { decision: string; reviewer: string };
};

async function api<T>(url: string, body?: object): Promise<T> {
  const r = await fetch(url, body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(`Request failed (${r.status})`);
  return r.json();
}

function App() {
  const [dataset, setDataset] = useState("domino");
  const [risks, setRisks] = useState<Risk[]>([]);
  const [current, setCurrent] = useState<Review>();
  const [log, setLog] = useState<Review[]>([]);
  const [reviewer, setReviewer] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(task: () => Promise<void>) {
    setBusy(true); setError("");
    try { await task(); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  }
  useEffect(() => {
    setCurrent(undefined); setRisks([]);
    run(async () => {
      setRisks(await api<Risk[]>(`/api/risks?dataset=${dataset}`));
      setLog(await api<Review[]>("/api/log"));
    });
  }, [dataset]);

  const open = (r: Risk) => run(async () =>
    setCurrent(await api<Review>("/api/reviews", { dataset, user: r.user, permission: r.permission })));
  const decide = (decision: string) => run(async () => {
    setCurrent(await api<Review>(`/api/reviews/${current!.id}/decision`, { decision, reviewer }));
    setLog(await api<Review[]>("/api/log"));
  });

  return (
    <main>
      <header>
        <h1>AccessLens</h1>
        <label>Dataset
          <select value={dataset} disabled={busy} onChange={(e) => setDataset(e.target.value)}>
            <option value="domino">Lotus Domino</option><option value="firewall">Firewall</option>
          </select>
        </label>
      </header>
      {error && <p role="alert">{error}</p>}
      <div className="columns">
        <section>
          <h2>Unusual access</h2>
          <table>
            <thead><tr><th>User</th><th>Permission</th><th>Held by peers</th><th /></tr></thead>
            <tbody>{risks.map((r) => (
              <tr key={`${r.user}-${r.permission}`}>
                <td>{r.user}</td><td>{r.permission}</td>
                <td><meter min={0} max={1} value={r.peer_share} /> {Math.round(r.peer_share * 100)}%</td>
                <td><button disabled={busy} onClick={() => open(r)}>Review</button></td>
              </tr>))}
            </tbody>
          </table>
        </section>
        <aside>
          <h2>Review</h2>
          {!current ? <p>Choose an assignment to review.</p> : <>
            <p>User {current.user}, permission {current.permission}</p>
            <p><strong>Suggested: {current.advice.recommendation}</strong></p>
            <p>{current.advice.explanation}</p>
            <p><small>Written by {current.source === "llm" ? "the language model" : "the built-in rule"}</small></p>
            {current.decision
              ? <p>{current.decision.decision === "approve" ? "Approved" : "Rejected"} by {current.decision.reviewer}</p>
              : <>
                <label>Your name <input value={reviewer} maxLength={80} onChange={(e) => setReviewer(e.target.value)} /></label>
                <button disabled={busy || !reviewer.trim()} onClick={() => decide("approve")}>Approve suggestion</button>
                <button disabled={busy || !reviewer.trim()} onClick={() => decide("reject")}>Reject suggestion</button>
              </>}
          </>}
          <h2>Decisions</h2>
          {log.length === 0 ? <p>No decisions yet.</p> : <ul>{log.map((l) => (
            <li key={l.id}>{l.dataset}: user {l.user}, permission {l.permission}. Suggested {l.advice.recommendation},
              {" "}{l.decision!.decision === "approve" ? "approved" : "rejected"} by {l.decision!.reviewer}.</li>))}</ul>}
        </aside>
      </div>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
