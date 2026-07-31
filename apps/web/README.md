# SentinelOps Web

The SentinelOps dashboard is a React and TypeScript single-page application
built with Vite. It presents the API's dashboard read models without duplicating
monitoring or incident business rules in the browser.

## Prerequisites

- Node.js 22 or later
- The SentinelOps API running on `http://127.0.0.1:8000`

## Install dependencies

```bash
npm ci
```

## Run locally

```bash
npm run dev
```

Open <http://127.0.0.1:5173>. During development, Vite proxies requests from
`/api` to the local FastAPI server and removes the `/api` prefix. This keeps the
browser on one origin without enabling broad CORS rules in the API.

Set `VITE_API_BASE_URL` when a deployed environment exposes the API at a
different base URL. A same-origin reverse proxy is the preferred production
setup.

## Quality checks

```bash
npm run typecheck
npm run lint
npm run format:check
npm run test
npm run build
```

The dashboard uses hash-based navigation so every view works on static hosting
without server rewrite rules. It includes the service overview, paginated check
history, and incident views with all, open, and resolved filters.

Vitest and Testing Library cover the typed API clients, navigation, pagination,
filters, and populated, empty, and error states.
