# Operatium frontend

React, TypeScript, Vite and Tailwind. Setup for the whole project is in the [root README](../README.md).

```bash
npm ci
npm run dev
npm run lint
npm run build
```

The app talks to `http://127.0.0.1:8000` by default. Set `VITE_API_URL` in `.env.local` to point it elsewhere; the WebSocket address is derived from it, or can be set with `VITE_WS_URL`.

## Layout

| Folder | Contents |
| --- | --- |
| `src/pages` | Boardroom, new startup form, workspace and report screens |
| `src/components` | Office artwork, timeline, header, cards and modals |
| `src/hooks` | `useBoardMeeting`, which loads a meeting and drives the live session |
| `src/store` | Zustand store holding the current meeting |
| `src/services` | REST client and WebSocket exchange |
| `src/utils` | Report export and small helpers |
