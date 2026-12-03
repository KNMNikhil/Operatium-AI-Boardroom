import { create } from 'zustand';
import type { MeetingDetails, Report } from '../services/api';

/** talking: the board has the floor. open: the founder may ask. interrupted: the run failed part way. */
export type Phase = 'idle' | 'talking' | 'open' | 'interrupted' | 'closed';

export interface TimelineEntry {
  id: string;
  text: string;
  role?: string;
  stage?: string;
}

export interface LiveMessage {
  executive: string;
  stage: string;
  content: string;
}

interface MeetingState {
  details: MeetingDetails | null;
  phase: Phase;
  timeline: TimelineEntry[];
  live: LiveMessage | null;
  report: Report | null;
  startedAt: number | null;
  endedAt: number | null;

  reset: () => void;
  load: (details: MeetingDetails) => void;
  note: (text: string) => void;
  say: (role: string, text: string, stage?: string) => void;
  startSpeaking: (executive: string, stage: string) => void;
  appendToken: (token: string) => void;
  finishSpeaking: () => void;
  takeFloor: () => void;
  openFloor: () => void;
  interrupt: (reason: string) => void;
  close: () => void;
  setReport: (report: Report) => void;
}

let sequence = 0;
const entry = (text: string, role?: string, stage?: string): TimelineEntry => ({
  id: `entry-${sequence++}`,
  text,
  role,
  stage,
});

export const SYSTEM = 'system';

const initialState = {
  details: null,
  phase: 'idle' as Phase,
  timeline: [entry('The Executive Board is assembled. Awaiting your startup concept...')],
  live: null,
  report: null,
  startedAt: null,
  endedAt: null,
};

export const useMeetingStore = create<MeetingState>((set) => ({
  ...initialState,

  reset: () => set(initialState),

  load: (details) => {
    const finished = details.status === 'completed';
    const last = details.messages.at(-1);
    const started = Date.parse(details.messages[0]?.created_at ?? details.created_at);
    set({
      details,
      phase: finished ? (details.report ? 'closed' : 'open') : 'talking',
      report: details.report,
      live: null,
      startedAt: finished ? started : Date.now(),
      endedAt: finished ? Date.parse(last?.created_at ?? details.created_at) : null,
      timeline: [
        entry(`The Executive Board is assembled to evaluate ${details.startup.name}.`),
        entry('Meeting Started', SYSTEM),
        ...details.messages.map((m) => entry(m.content, m.executive_role, m.stage)),
        ...(finished ? [entry('Any questions?', SYSTEM)] : []),
      ],
    });
  },

  note: (text) => set((state) => ({ timeline: [...state.timeline, entry(text, SYSTEM)] })),

  say: (role, text, stage) => set((state) => ({ timeline: [...state.timeline, entry(text, role, stage)] })),

  startSpeaking: (executive, stage) => set({ live: { executive, stage, content: '' } }),

  appendToken: (token) =>
    set((state) => (state.live ? { live: { ...state.live, content: state.live.content + token } } : state)),

  finishSpeaking: () =>
    set((state) =>
      state.live
        ? { live: null, timeline: [...state.timeline, entry(state.live.content.trim(), state.live.executive, state.live.stage)] }
        : state,
    ),

  // The clock stops while a meeting is wrapped up, so shift the start past the pause.
  takeFloor: () =>
    set((state) => ({
      phase: 'talking',
      endedAt: null,
      startedAt: state.startedAt && state.endedAt ? Date.now() - (state.endedAt - state.startedAt) : state.startedAt,
    })),

  openFloor: () =>
    set((state) => ({ phase: 'open', live: null, timeline: [...state.timeline, entry('Any questions?', SYSTEM)] })),

  interrupt: (reason) =>
    set((state) => ({ phase: 'interrupted', live: null, endedAt: Date.now(), timeline: [...state.timeline, entry(reason, SYSTEM)] })),

  close: () =>
    set((state) =>
      state.phase === 'closed'
        ? state
        : { phase: 'closed', live: null, endedAt: state.endedAt ?? Date.now(), timeline: [...state.timeline, entry('Meeting Ended', SYSTEM)] },
    ),

  setReport: (report) => set({ report }),
}));
