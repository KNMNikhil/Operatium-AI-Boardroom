# Contributing

1. Fork and create a branch: `git checkout -b feat/short-description`.
2. Backend: `cd backend && pip install -r requirements-dev.txt && pytest`.
3. Frontend: `cd frontend && npm ci && npm run dev` (build check: `npx vite build`).
4. Keep PRs small and focused; CI must pass.
5. Use Conventional Commit prefixes (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
