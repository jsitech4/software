import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { PrivacyFirstCollector } from './collector';
import './styles.css';

type SessionStatus = { state: string; auth_strength: number; role: string; consent_active: boolean };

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
    setStatus(response.ok ? 'Window submitted.' : 'Not submitted: sign in and ensure an active session.');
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

  return <main>
    <h1>Participant Portal</h1>
    <p className="notice">No typed text, password, OTP, key code, raw pointer path, or activity outside this portal is collected.</p>
    <a className="login" href="/api/v1/auth/login">{session ? 'Start a new secure sign-in' : 'Sign in securely'}</a>
    <label><input type="checkbox" checked={consent} disabled={!session || consentUpdating} onChange={event => void updateConsent(event.target.checked)} /> I consent to the approved research collection described above.</label>
    <section aria-label="enrollment"><h2>Enrollment</h2><p>Registers a privacy-limited synthetic browser context after active consent.</p><label>Test browser label <input value={enrollmentLabel} maxLength={96} pattern="[A-Za-z0-9_.-]+" onChange={event => setEnrollmentLabel(event.target.value)} disabled={!session || !consent || enrollmentStarting} /></label><button disabled={!session || !consent || enrollmentStarting || enrollmentLabel.length < 3} onClick={() => void startEnrollment()}>Start consent-gated enrollment</button></section>
    <section ref={box} aria-label="approved research task"><h2>Practice task</h2><p>Type a non-sensitive practice sentence. It is not stored.</p><input data-behavior-approved="true" aria-label="Practice text" autoComplete="off" disabled={!consent} /><button disabled={!consent} onClick={submit}>Submit observation window</button></section>
    <p role="status">{status}</p>
    <button disabled={!session || !consent || consentUpdating} onClick={() => void updateConsent(false)}>Withdraw consent</button>
  </main>;
}

createRoot(document.getElementById('root')!).render(<App />);

