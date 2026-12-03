export const API_BASE: string = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export interface Startup {
  id: string;
  name: string;
  description: string;
  industry: string;
  stage: string;
  validation_score: number;
  executives: string[];
  meeting_count: number;
  created_at: string;
  meetings?: Meeting[];
  reports?: Report[];
}

export interface Meeting {
  id: string;
  startup_id: string;
  meeting_type: string;
  executives: string[];
  status: string;
  created_at: string;
  completed_at?: string;
}

export interface MeetingDetails extends Meeting {
  startup: Startup;
  messages: MeetingMessage[];
  report: Report | null;
}

export interface MeetingMessage {
  id: string;
  executive_role: string;
  content: string;
  stage: string;
  created_at: string;
}

export interface ReportContent {
  validation_score?: number;
  elevator_pitch?: string;
  dashboard?: Record<string, number>;
  strengths?: string[];
  risks?: string[];
  recommendations?: string[];
  decisions?: string[];
  next_steps?: string[];
  assumptions?: string[];
  kill_criteria?: string[];
  interview_playbook?: string;
  competitor_threats?: string;
  burn_rate_calc?: string;
  analysis?: Record<string, string>;
  qa_history?: { question: string; answer: string }[];
}

export interface Report {
  id: string;
  meeting_id: string;
  content: ReportContent;
  created_at: string;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
  } catch {
    throw new Error('Cannot reach the server. Make sure the backend is running.');
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = Array.isArray(body.detail)
      ? body.detail.map((item: { loc: string[]; msg: string }) => `${item.loc.at(-1)}: ${item.msg}`).join(', ')
      : body.detail || body.error;
    throw new Error(detail || response.statusText);
  }
  return response.json();
}

const post = <T>(path: string, body?: unknown) =>
  request<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) });

export const api = {
  createStartup: (payload: { name: string; description: string; industry: string; executives: string[] }) =>
    post<Startup>('/api/startups', payload),
  classifyStartup: (description: string) =>
    post<{ primary: string; secondary: string; tertiary: string }>('/api/startups/classify', { description }),
  listStartups: () => request<Startup[]>('/api/startups'),
  getStartup: (id: string) => request<Startup>(`/api/startups/${id}`),
  deleteStartup: (id: string) => request<{ status: string }>(`/api/startups/${id}`, { method: 'DELETE' }),

  createMeeting: (payload: { startup_id: string; meeting_type: string; executives: string[]; updates?: string }) =>
    post<Meeting>('/api/meetings', payload),
  getMeeting: (id: string) => request<MeetingDetails>(`/api/meetings/${id}`),
  endMeeting: (id: string) => post<{ status: string }>(`/api/meetings/${id}/end`),
  generateReport: (id: string) => post<{ report: Report }>(`/api/meetings/${id}/report`),
  pivotMeeting: (id: string) => post<{ meeting_id: string; name: string }>(`/api/meetings/${id}/pivot`),
};
