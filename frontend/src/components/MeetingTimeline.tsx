import { useEffect, useRef, useState } from 'react';
import { SYSTEM, useMeetingStore, type TimelineEntry } from '../store/useMeetingStore';
import { QAModal } from './QAModal';

const formatTime = (ms: number) => {
  const seconds = Math.max(0, Math.floor(ms / 1000));
  const parts = [Math.floor(seconds / 60), seconds % 60];
  return parts.map((part) => String(part).padStart(2, '0')).join(':');
};

function MeetingClock() {
  const startedAt = useMeetingStore((state) => state.startedAt);
  const endedAt = useMeetingStore((state) => state.endedAt);
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (endedAt) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [endedAt]);

  if (!startedAt) return null;
  return (
    <div className="rounded-full border-2 border-black bg-white px-3 text-lg font-bold">
      {formatTime((endedAt ?? now) - startedAt)}
    </div>
  );
}

function Entry({ entry, onOpen }: { entry: TimelineEntry; onOpen: (answer: string) => void }) {
  if (entry.role === SYSTEM) {
    return <div className="my-4 border-y-2 border-black/20 py-2 text-center font-bold text-black/60 italic">{entry.text}</div>;
  }
  const isAnswer = entry.role === 'CEO' && entry.stage === 'followup';
  return (
    <div className="border-l-2 border-black py-1 pl-3 break-words">
      {entry.role && <span className="mr-2 font-bold">{entry.role}:</span>}
      {isAnswer ? (
        <div className="mt-2">
          <span className="mb-2 block font-bold text-black/80">I've gathered the team's thoughts.</span>
          <button onClick={() => onOpen(entry.text)} className="btn bg-white text-base">
            View Detailed Answer
          </button>
        </div>
      ) : (
        <span className="text-black/80">{entry.text}</span>
      )}
    </div>
  );
}

export function MeetingTimeline() {
  const timeline = useMeetingStore((state) => state.timeline);
  const live = useMeetingStore((state) => state.live);
  const scroller = useRef<HTMLDivElement>(null);
  const [isScrolledUp, setScrolledUp] = useState(false);
  const isPinned = useRef(true);
  const [answer, setAnswer] = useState('');

  const scrollToBottom = () => scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: 'smooth' });

  // Follow the conversation unless the reader has scrolled back.
  useEffect(() => {
    if (scroller.current && isPinned.current) scroller.current.scrollTop = scroller.current.scrollHeight;
  }, [timeline, live]);

  const handleScroll = () => {
    const box = scroller.current;
    if (!box) return;
    isPinned.current = box.scrollHeight - box.scrollTop - box.clientHeight <= 50;
    setScrolledUp(!isPinned.current);
  };

  return (
    <aside className="absolute top-60 right-4 bottom-48 left-4 z-10 flex rotate-1 flex-col rounded-lg border-2 border-black bg-paper p-4 shadow-sketch sm:bottom-36 md:top-36 md:right-6 md:left-auto md:w-80">
      <div className="mb-4 border-b-2 border-black pb-3">
        <div className="flex items-center justify-between">
          <h2 className="text-2xl font-bold">Timeline</h2>
          <MeetingClock />
        </div>
        {live && (
          <div className="mt-3 ml-auto w-fit max-w-full -rotate-2 rounded border-2 border-black px-2 py-1 text-base font-bold">
            {live.executive} speaking<span className="ml-1 animate-pulse">...</span>
          </div>
        )}
      </div>

      <div ref={scroller} onScroll={handleScroll} className="flex-1 space-y-4 overflow-y-auto pr-2 text-lg">
        {timeline.map((entry) => (
          <Entry key={entry.id} entry={entry} onOpen={setAnswer} />
        ))}
        {live && (
          <div className="border-l-2 border-black bg-white/50 py-1 pl-3 break-words">
            <span className="mr-2 font-bold">{live.executive}:</span>
            <span className="text-black/80">
              {live.executive === 'CEO' && live.stage === 'followup' ? 'Preparing a detailed answer...' : live.content}
            </span>
            <span className="ml-1 inline-block h-4 w-2 animate-pulse bg-black/40" />
          </div>
        )}
      </div>

      {isScrolledUp && (
        <button onClick={scrollToBottom} aria-label="Scroll to latest" className="btn absolute bottom-4 left-1/2 -translate-x-1/2 rounded-full px-3 py-1">
          ↓
        </button>
      )}

      <QAModal content={answer} onClose={() => setAnswer('')} />
    </aside>
  );
}
