import { Link } from 'react-router-dom';
import { useMeetingStore } from '../store/useMeetingStore';
import { boardModes } from '../utils/meeting';
import { ModeBadges } from './ModeBadges';

interface Props {
  hasReport: boolean;
  isGeneratingReport: boolean;
  onEndMeeting: () => void;
  onOpenReport: () => void;
}

export function BoardHeader({ hasReport, isGeneratingReport, onEndMeeting, onOpenReport }: Props) {
  const details = useMeetingStore((state) => state.details);
  const isLive = useMeetingStore((state) => state.phase === 'talking');
  const isOver = useMeetingStore((state) => state.phase === 'closed');

  return (
    <header className="pointer-events-none absolute inset-x-0 top-0 z-30 flex flex-wrap items-start justify-between gap-3 px-6 py-5">
      <Link to="/" className="pointer-events-auto flex items-center gap-3">
        <span className="flex size-8 -rotate-3 items-center justify-center rounded border-2 border-black text-lg font-extrabold">O</span>
        <span>
          <span className="block text-2xl font-bold">Operatium</span>
          <span className="block text-sm font-semibold tracking-widest text-black/60 uppercase">AI Executive Team</span>
          {details && (
            <span className={`mt-1 flex items-center gap-2 text-sm font-bold ${isLive ? 'text-red-600' : 'text-green-700'}`}>
              {isLive && <span className="size-2 animate-pulse rounded-full bg-red-500" />}
              {isLive ? 'BOARD IS LIVE' : isOver ? 'MEETING ENDED' : 'FLOOR IS OPEN'}
            </span>
          )}
        </span>
      </Link>

      {details && (
        <div className="pointer-events-auto order-last mx-auto flex max-w-full flex-col items-center gap-1 rounded-xl border-2 border-black bg-paper/90 px-5 py-2 shadow-sketch xl:order-none">
          <span className="max-w-md truncate text-2xl font-extrabold">{details.startup.name}</span>
          <ModeBadges modes={boardModes(details)} />
        </div>
      )}

      <nav className="pointer-events-auto flex items-center gap-3">
        {isLive && (
          <button onClick={onEndMeeting} className="btn btn-danger -rotate-1">
            End Meeting
          </button>
        )}
        <Link to="/workspace" className="btn rotate-1">
          My Startups
        </Link>
        <Link to="/new" className="btn btn-dark -rotate-2">
          + New Startup
        </Link>
        {hasReport && (
          <button onClick={onOpenReport} disabled={isGeneratingReport} className="btn btn-dark -rotate-2">
            {isGeneratingReport ? 'Generating...' : 'View Report'}
          </button>
        )}
      </nav>
    </header>
  );
}
