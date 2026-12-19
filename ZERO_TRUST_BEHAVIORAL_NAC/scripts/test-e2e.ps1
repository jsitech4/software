$ErrorActionPreference = 'Stop'

try {
    $health = curl.exe -sS -o NUL -w '%{http_code}' http://localhost/api/v1/health/live
}
catch {
    throw 'The local stack is not reachable. Start it with docker compose up -d first.'
}

if ($health -ne '200') {
    throw "The API health endpoint returned HTTP $health. Start and wait for the local stack before E2E testing."
}

npm --prefix tests/e2e ci
npm --prefix tests/e2e run test
