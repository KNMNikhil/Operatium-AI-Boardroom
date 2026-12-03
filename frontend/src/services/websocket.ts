import { API_BASE } from './api';

const WS_BASE: string = import.meta.env.VITE_WS_URL || API_BASE.replace(/^http/, 'ws');

export type BoardEvent =
  | { type: 'stage_change'; stage: string }
  | { type: 'speaking' | 'message_complete'; executive: string; stage: string }
  | { type: 'token'; executive: string; stage: string; token: string }
  | { type: 'meeting_complete' }
  | { type: 'error'; data: string };

/**
 * Runs one exchange with the board over its own socket: the meeting itself ({})
 * or a follow-up question. Returns a function that abandons the exchange.
 */
export function openExchange(
  meetingId: string,
  payload: { followup_question?: string },
  onEvent: (event: BoardEvent) => void,
): () => void {
  const socket = new WebSocket(`${WS_BASE}/api/meetings/ws/${meetingId}`);
  let settled = false;

  socket.onopen = () => socket.send(JSON.stringify(payload));
  socket.onmessage = (message) => {
    if (settled) return;
    const event: BoardEvent = JSON.parse(message.data);
    settled = event.type === 'meeting_complete' || event.type === 'error';
    onEvent(event);
  };
  socket.onclose = () => {
    if (settled) return;
    settled = true;
    onEvent({ type: 'error', data: 'Connection to the boardroom was lost. Reload to resume.' });
  };

  return () => {
    settled = true;
    socket.close();
  };
}
