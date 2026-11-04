import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

type SessionStatus = { id: string; role: string; auth_strength: number };
type Overview = {
  active_sessions: number;
  pending_challenges: number;
  restricted_or_revoked_sessions: number;
  completed_research_enrollments: number;
  completed_non_research_tests: number;
  data_notice: string;
};
type Participant = {
  id: string;
  pseudonym: string;
  role: string;
  enrollment_state: string;
};
type SessionRow = {
  id: string;
  pseudonym: string;
  role: string;
  state: string;
  auth_strength: number;
};
type AuditRow = {
  id: string;
  created_at: string;
  event_type: string;
  correlation_id: string;
};
type ModelRow = {
  id: string;
  pseudonym: string;
  model_type: string;
  lifecycle_state: string;
  feature_schema_version: string;
};
type Page<T> = { items: T[] };

const csrf = () =>
  document.cookie
    .split("; ")
    .find((value) => value.startsWith("zt_csrf="))
    ?.split("=")[1] ?? "";

async function get<T>(path: string): Promise<T> {
  const response = await fetch(path, { credentials: "same-origin" });
  if (!response.ok) throw new Error(`${response.status}`);
  return response.json() as Promise<T>;
}

function App() {
  const [status, setStatus] = useState("Checking administrator session.");
  const [authorized, setAuthorized] = useState(false);
  const [overview, setOverview] = useState<Overview>();
  const [participants, setParticipants] = useState<Participant[]>([]);
  const [sessions, setSessions] = useState<SessionRow[]>([]);
  const [audit, setAudit] = useState<AuditRow[]>([]);
  const [models, setModels] = useState<ModelRow[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState("");
  const [revokingSessionId, setRevokingSessionId] = useState("");

  useEffect(() => {
    let active = true;
    void (async () => {
      try {
        const session = await get<SessionStatus>("/api/v1/auth/session");
        if (session.role !== "admin") {
          if (active)
            setStatus(
              "Administrator role required. Sign in with an approved administrator account.",
            );
          return;
        }
        setCurrentSessionId(session.id);
        if (session.auth_strength < 2) {
          if (active)
            setStatus(
              "Administrator MFA is required. Complete the Keycloak OTP challenge and sign in again.",
            );
          return;
        }
        const [summary, people, currentSessions, events, currentModels] =
          await Promise.all([
            get<Overview>("/api/v1/admin/overview"),
            get<Page<Participant>>("/api/v1/participants?limit=10"),
            get<Page<SessionRow>>("/api/v1/admin/sessions?limit=10"),
            get<Page<AuditRow>>("/api/v1/admin/audit?limit=10"),
            get<Page<ModelRow>>("/api/v1/admin/models?limit=10"),
          ]);
        if (!active) return;
        setOverview(summary);
        setParticipants(people.items);
        setSessions(currentSessions.items);
        setAudit(events.items);
        setModels(currentModels.items);
        setAuthorized(true);
        setStatus(summary.data_notice);
      } catch {
        if (active)
          setStatus(
            "No administrator session is available. Sign in to load operational data.",
          );
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  async function revokeSession(session: SessionRow) {
    if (session.id === currentSessionId) {
      setStatus("For safety, do not revoke the current administrator session from this screen.");
      return;
    }
    if (!window.confirm(`Revoke the ${session.role} session for ${session.pseudonym}? This takes effect on its next protected request.`)) return;
    setRevokingSessionId(session.id);
    try {
      const response = await fetch(`/api/v1/sessions/${session.id}/revoke`, {
        method: "POST",
        credentials: "same-origin",
        headers: { "content-type": "application/json", "x-csrf-token": csrf() },
        body: JSON.stringify({ reason: "administrator_dashboard_revoke" }),
      });
      if (!response.ok) throw new Error(`${response.status}`);
      setSessions((current) => current.map((item) => item.id === session.id ? { ...item, state: "revoked" } : item));
      setStatus(`Session for ${session.pseudonym} was revoked. The next protected request must be denied.`);
    } catch {
      setStatus("The session was not revoked. Refresh the dashboard and try again.");
    } finally {
      setRevokingSessionId("");
    }
  }

  return (
    <main>
      <aside>
        <h1>ZT NAC</h1>
        <p>Administrator operations</p>
        <nav aria-label="Dashboard sections">
          <a href="#overview">Overview</a>
          <a href="#participants">Participants</a>
          <a href="#sessions">Sessions</a>
          <a href="#models">Models</a>
          <a href="#audit">Audit</a>
        </nav>
        <a className="login" href="/api/v1/auth/login?return_path=/admin/">
          Sign in securely
        </a>
      </aside>
      <section>
        <h2>Operations dashboard</h2>
        <p className="warning">
          Only pseudonymous operational metadata is displayed. Behavioural
          feature vectors and raw interaction content are never displayed here.
        </p>
        <p role="status">{status}</p>
        {authorized && (
          <>
            <div id="overview" className="cards">
              <article>
                <span>Active sessions</span>
                <strong>{overview?.active_sessions ?? 0}</strong>
              </article>
              <article>
                <span>Pending challenges</span>
                <strong>{overview?.pending_challenges ?? 0}</strong>
              </article>
              <article>
                <span>Restricted or revoked</span>
                <strong>{overview?.restricted_or_revoked_sessions ?? 0}</strong>
              </article>
              <article>
                <span>Completed research enrollment</span>
                <strong>{overview?.completed_research_enrollments ?? 0}</strong>
              </article>
              <article>
                <span>Completed local tests</span>
                <strong>{overview?.completed_non_research_tests ?? 0}</strong>
              </article>
            </div>
            <DataTable
              id="participants"
              title="Participants"
              headers={["Pseudonym", "Role", "Enrollment"]}
              rows={participants.map((p) => [
                p.pseudonym,
                p.role,
                p.enrollment_state,
              ])}
              empty="No participant records."
            />
            <section id="sessions" className="panel"><h3>Sessions</h3>{sessions.length === 0 ? <p>No sessions.</p> : <div className="table-wrap"><table><thead><tr><th>Pseudonym</th><th>Role</th><th>State</th><th>MFA strength</th><th>Action</th></tr></thead><tbody>{sessions.map((session) => <tr key={session.id}><td>{session.pseudonym}</td><td>{session.role}</td><td>{session.state}</td><td>{session.auth_strength}</td><td><button className="revoke" disabled={session.state === "revoked" || session.id === currentSessionId || revokingSessionId === session.id} onClick={() => void revokeSession(session)}>{session.id === currentSessionId ? "Current session" : session.state === "revoked" ? "Revoked" : revokingSessionId === session.id ? "Revoking..." : "Revoke"}</button></td></tr>)}</tbody></table></div>}</section>
            <DataTable
              id="models"
              title="Model registry"
              headers={["Pseudonym", "Model", "State", "Schema"]}
              rows={models.map((m) => [
                m.pseudonym,
                m.model_type,
                m.lifecycle_state,
                m.feature_schema_version,
              ])}
              empty="No registered models. Local test data cannot create one."
            />
            <DataTable
              id="audit"
              title="Recent audit events"
              headers={["Time", "Event", "Correlation"]}
              rows={audit.map((event) => [
                new Date(event.created_at).toLocaleString(),
                event.event_type,
                event.correlation_id,
              ])}
              empty="No audit events."
            />
          </>
        )}
      </section>
    </main>
  );
}

function DataTable({
  id,
  title,
  headers,
  rows,
  empty,
}: {
  id: string;
  title: string;
  headers: string[];
  rows: string[][];
  empty: string;
}) {
  return (
    <section id={id} className="panel">
      <h3>{title}</h3>
      {rows.length === 0 ? (
        <p>{empty}</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {headers.map((header) => (
                  <th key={header}>{header}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, index) => (
                <tr key={`${id}-${index}`}>
                  {row.map((cell, cellIndex) => (
                    <td key={`${id}-${index}-${cellIndex}`}>{cell}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
