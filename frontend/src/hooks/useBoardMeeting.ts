import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../services/api';
import { openExchange, type BoardEvent } from '../services/websocket';
import { useMeetingStore } from '../store/useMeetingStore';
import { errorMessage } from '../utils/meeting';

/** Loads a meeting, runs it if unfinished, and exposes what the founder can do with it. */
export function useBoardMeeting(meetingId: string | null) {
  const abandon = useRef<() => void>(() => {});
  const [attempt, setAttempt] = useState(0);
  const [isGeneratingReport, setGeneratingReport] = useState(false);

  const converse = useCallback((id: string, payload: { followup_question?: string }) => {
    const store = useMeetingStore.getState;
    abandon.current = openExchange(id, payload, (event: BoardEvent) => {
      switch (event.type) {
        case 'speaking':
          store().startSpeaking(event.executive, event.stage);
          break;
        case 'token':
          store().appendToken(event.token);
          break;
        case 'message_complete':
          store().finishSpeaking();
          break;
        case 'meeting_complete':
          store().openFloor();
          break;
        case 'error':
          if (payload.followup_question) {
            store().note(event.data);
            store().openFloor();
          } else {
            store().interrupt(event.data);
          }
          break;
      }
    });
  }, []);

  useEffect(() => {
    const store = useMeetingStore.getState;
    let cancelled = false;
    store().reset();
    if (!meetingId) return;

    api
      .getMeeting(meetingId)
      .then((details) => {
        if (cancelled) return;
        store().load(details);
        if (details.status !== 'completed') converse(meetingId, {});
      })
      .catch((error) => !cancelled && store().note(`Could not load the meeting: ${errorMessage(error)}`));

    return () => {
      cancelled = true;
      abandon.current();
    };
  }, [meetingId, attempt, converse]);

  const ask = (question: string) => {
    if (!meetingId) return;
    useMeetingStore.getState().takeFloor();
    useMeetingStore.getState().say('Founder', question, 'followup');
    converse(meetingId, { followup_question: question });
  };

  const reload = () => setAttempt((count) => count + 1);

  const endMeeting = async () => {
    if (!meetingId) return;
    abandon.current();
    try {
      await api.endMeeting(meetingId);
    } catch (error) {
      alert(`Failed to end the meeting: ${errorMessage(error)}`);
    }
    reload();
  };

  const generateReport = async () => {
    if (!meetingId) return false;
    setGeneratingReport(true);
    try {
      const { report } = await api.generateReport(meetingId);
      useMeetingStore.getState().setReport(report);
      useMeetingStore.getState().close();
      return true;
    } catch (error) {
      alert(`Failed to generate the report: ${errorMessage(error)}`);
      return false;
    } finally {
      setGeneratingReport(false);
    }
  };

  return { ask, reload, endMeeting, generateReport, isGeneratingReport };
}
