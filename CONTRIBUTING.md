# Contributing

1. Fork the repository and create a branch: `git checkout -b feat/short-description`.
2. Backend: `cd backend && pip install -r requirements-dev.txt && pytest`.
3. Offline evals: `python evals/run_evals.py`.
4. Frontend: `cd frontend && npm ci && npm run lint && npm run build`.
5. Keep pull requests small and focused, and add a test when you fix a bug.
6. Use Conventional Commit prefixes (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).

Backend tests run against the in-memory database and stand-in model in `backend/tests/fakes.py`, so no credentials are needed.

To load test a running backend, `pip install locust` and run `locust -f backend/locustfile.py`.
