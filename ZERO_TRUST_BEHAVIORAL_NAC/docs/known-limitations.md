# Known limitations

Browser telemetry can be forged and only supplies risk evidence. Keycloak realm import provisions TOTP policy but does not prove an end-user enrolment or step-up flow in this environment. OPA policy is supplied as a tested policy artifact; the live adapter presently evaluates the equivalent Python policy so that identity/session lookup stays authoritative. Long-lived streams and WebSockets are not supported behind the protected route. No real participants, empirical accuracy, penetration test, load test, Docker runtime, or remote deployment has been completed.

