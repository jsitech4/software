import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { PrivacyFirstCollector } from './collector';
import './styles.css';

type SessionStatus = { state: string; auth_strength: number; role: string; consent_active: boolean };
type CandidateModel = 'robust_distance' | 'isolation_forest' | 'one_class_svm';

const csrf = () => document.cookie.split('; ').find(x => x.startsWith('zt_csrf='))?.split('=')[1] ?? '';

function App() {
  const box = useRef<HTMLDivElement>(null);
  const [consent, setConsent] = useState(false);
  const [status, setStatus] = useState('Checking local session status.');
  const [collector, setCollector] = useState<PrivacyFirstCollector>();
  const [session, setSession] = useState<SessionStatus | null>(null);
  const [consentUpdating, setConsentUpdating] = useState(false);
  const [enrollmentLabel, setEnrollmentLabel] = useState('demo-browser-1');
  const [enrollmentStarting, setEnrollmentStarting] = useState(false);
  const [candidateModel, setCandidateModel] = useState<CandidateModel>('robust_distance');
  const [training, setTraining] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  useEffect(() => {
    let active = true;
    fetch('/api/v1/auth/session', { credentials: 'same-origin' })
      .then(async response => response.ok ? response.json() as Promise<SessionStatus> : null)
      .then(current => {
        if (!active) return;
        setSession(current);
        setConsent(Boolean(current?.consent_active));
        setStatus(current
          ? `Signed in as ${current.role}. Authentication strength: ${current.auth_strength}. ${current.consent_active ? 'Active consent is recorded.' : 'Provide consent before collection starts.'}`
          : 'Sign in, then provide consent before collection starts.');
      })
      .catch(() => active && setStatus('Unable to check session status. Refresh and try again.'));
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (consent && box.current) {
      const c = new PrivacyFirstCollector(box.current, 'typing');
      c.start();
      setCollector(c);
      setStatus('Collecting approved aggregate telemetry in this task only.');
      return () => c.stop();
    }
  }, [consent]);

  async function submit() {
    if (!collector) return;
    const body = collector.finalize(30);
    const response = await fetch('/api/v1/behavior/windows', {
      method: 'POST', credentials: 'same-origin',
      headers: { 'content-type': 'application/json', 'x-csrf-token': csrf() },
      body: JSON.stringify(body),
    });
    if (response.ok) {
      const result = await response.json() as { session_state?: string };
      if (result.session_state && session) {
        setSession({ ...session, state: result.session_state });
      }
      setStatus(result.session_state === 'challenge-required'
        ? 'Window submitted. Additional authentication is required before protected access.'
        : 'Window submitted.');
    } else if (response.status === 429) {
      const retryAfter = response.headers.get('retry-after');
      setStatus(`Submission rate limited. Try again in ${retryAfter ?? 'a short'} seconds.`);
    } else if (response.status === 503) {
      setStatus('Submission was not accepted because the protective rate-limit service is unavailable. Try again later.');
    } else if (response.status === 401 || response.status === 403) {
      setStatus('Not submitted: sign in and ensure an active session.');
    } else {
      setStatus('Window was not submitted. Refresh and try again.');
    }
  }

  async function updateConsent(next: boolean) {
    if (!session) {
      setStatus('Sign in before changing research consent.');
      return;
    }
    setConsentUpdating(true);
    try {
      const response = await fetch(next ? '/api/v1/consent' : '/api/v1/consent/withdraw', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'content-type': 'application/json', 'x-csrf-token': csrf() },
        body: next ? JSON.stringify({ scopes: ['behavioral-research'], export_eligible: false }) : undefined,
      });
      if (!response.ok) throw new Error('consent request failed');
      setConsent(next);
      setSession({ ...session, consent_active: next });
      setStatus(next
        ? 'Consent recorded. Collection is limited to the approved portal task.'
        : 'Consent withdrawn. New telemetry collection stopped; request data handling from the research team.');
    }
    catch {
      setStatus('Consent change was not recorded. Refresh and try again.');
    }
    finally {
      setConsentUpdating(false);
    }
  }

  async function logout() {
    if (!session) return;
    setSigningOut(true);
    try {
      const response = await fetch('/api/v1/auth/logout', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'x-csrf-token': csrf() },
      });
      if (!response.ok) throw new Error('logout failed');
      window.location.assign('/');
    }
    catch {
      setStatus('Sign out was not completed. Refresh and try again.');
      setSigningOut(false);
    }
  }

  async function startEnrollment() {
    if (!session || !consent) {
      setStatus('Active consent is required before enrollment can start.');
      return;
    }
    setEnrollmentStarting(true);
    const context = {
      browser_family: 'web-browser',
      browser_major: 'not-collected',
      platform_family: 'not-collected',
      screen_class: window.innerWidth < 768 ? 'small' : 'standard',
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'not-collected',
    };
    try {
      const device = await fetch('/api/v1/devices', {
        method: 'POST', credentials: 'same-origin',
        headers: { 'content-type': 'application/json', 'x-csrf-token': csrf() },
        body: JSON.stringify({ enrollment_label: enrollmentLabel, context }),
      });
      // A refresh may repeat the same synthetic label. Device registration is
      // idempotent from the participant journey's perspective; enrollment still
      // remains explicitly consent-gated below.
      if (!device.ok && device.status !== 409) throw new Error('device registration failed');
      const enrollment = await fetch('/api/v1/enrollments', {
        method: 'POST', credentials: 'same-origin',
        headers: { 'content-type': 'application/json', 'x-csrf-token': csrf() },
        body: JSON.stringify({ device_context: context }),
      });
      if (!enrollment.ok) throw new Error('enrollment start failed');
      setStatus('Consent-gated enrollment started with privacy-limited browser context.');
    }
    catch {
      setStatus('Enrollment was not started. Refresh and try again.');
    }
    finally {
      setEnrollmentStarting(false);
    }
  }

  async function createCandidate() {
    if (!session || !consent) {
      setStatus('Active consent and a secure participant session are required before candidate training.');
      return;
    }
    setTraining(true);
    try {
      const response = await fetch('/api/v1/models/train', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'content-type': 'application/json', 'x-csrf-token': csrf() },
        body: JSON.stringify({ model_type: candidateModel }),
      });
      if (response.status === 401 || response.status === 403) {
        setStatus('Candidate model was not created: sign in again and confirm that consent remains active.');
        return;
      }
      if (response.status === 422) {
        setStatus('Candidate model was not created because the required completed enrollment, session split, or usable training windows were not available.');
        return;
      }
      if (!response.ok) throw new Error('candidate training failed');
      const result = await response.json() as { lifecycle_state?: string };
      setStatus(`Candidate ${candidateModel.replaceAll('_', ' ')} model created. It cannot affect protected access until a separate administrator evaluation and promotion are completed.`);
      if (result.lifecycle_state !== 'candidate') {
        setStatus('The model request completed, but its lifecycle state was not candidate. Refresh before continuing.');
      }
    }
    catch {
      setStatus('Candidate model was not created. Refresh and try again.');
    }
    finally {
      setTraining(false);
    }
  }

  return <main>
    <h1>Participant Portal</h1>
    <p className="notice">No typed text, password, OTP, key code, raw pointer path, or activity outside this portal is collected.</p>
    <a className="login" href="/api/v1/auth/login">{session ? 'Start a new secure sign-in' : 'Sign in securely'}</a>
    <button disabled={!session || signingOut} onClick={() => void logout()}>{signingOut ? 'Signing out…' : 'Sign out'}</button>
    <label><input type="checkbox" checked={consent} disabled={!session || consentUpdating} onChange={event => void updateConsent(event.target.checked)} /> I consent to the approved research collection described above.</label>
    <section aria-label="enrollment"><h2>Enrollment</h2><p>Registers a privacy-limited synthetic browser context after active consent.</p><label>Test browser label <input value={enrollmentLabel} maxLength={96} pattern="[A-Za-z0-9_.-]+" onChange={event => setEnrollmentLabel(event.target.value)} disabled={!session || !consent || enrollmentStarting} /></label><button disabled={!session || !consent || enrollmentStarting || enrollmentLabel.length < 3} onClick={() => void startEnrollment()}>Start consent-gated enrollment</button></section>
    {session?.state === 'challenge-required' && <section aria-label="authentication challenge"><h2>Additional authentication required</h2><p>The server requires a new MFA check before protected access can continue.</p><a className="login" href="/api/v1/auth/step-up">Complete secure MFA step-up</a></section>}
    <section ref={box} aria-label="approved research task"><h2>Practice task</h2><p>Type a non-sensitive practice sentence. It is not stored.</p><input data-behavior-approved="true" aria-label="Practice text" autoComplete="off" disabled={!consent} /><button disabled={!consent} onClick={submit}>Submit observation window</button></section>
    <section aria-label="candidate model training"><h2>Candidate model training</h2><p>Creates a candidate from this participant's eligible, session-separated research data. It does not grant protected access or activate a model.</p><label>Candidate model <select value={candidateModel} onChange={event => setCandidateModel(event.target.value as CandidateModel)} disabled={!session || !consent || training}><option value="robust_distance">Robust distance</option><option value="isolation_forest">Isolation Forest</option><option value="one_class_svm">One-class SVM</option></select></label><button disabled={!session || !consent || training} onClick={() => void createCandidate()}>{training ? 'Creating candidate…' : 'Create candidate model'}</button></section>
    <p role="status">{status}</p>
    <button disabled={!session || !consent || consentUpdating} onClick={() => void updateConsent(false)}>Withdraw consent</button>
  </main>;
}

createRoot(document.getElementById('root')!).render(<App />);

