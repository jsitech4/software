# Stack and prerequisites

React/TypeScript/Vite apps, FastAPI/Pydantic/SQLAlchemy API, PostgreSQL, Redis, Keycloak 26, Envoy ext_authz, Caddy, OPA/Rego, and scikit-learn comprise the prototype. Docker image pins are in `compose.yaml`; Python package pins are in `services/api/requirements.txt`. Only Caddy publishes host ports; production publishes 80/443.

