import { motion } from 'framer-motion';
import type { Startup } from '../services/api';
import { pitchOnly } from '../utils/meeting';

const STAGE_COLORS: Record<string, string> = {
  idea: '#94a3b8',
  research: '#60a5fa',
  validation: '#facc15',
  mvp: '#fb923c',
  testing: '#c084fc',
  launch: '#4ade80',
  scaling: '#f43f5e',
};
const STAGE_ORDER = Object.keys(STAGE_COLORS);
const PREVIEW_LENGTH = 120;

const scoreColor = (score: number) => (score > 60 ? 'text-green-600' : score > 40 ? 'text-amber-700' : 'text-black');

interface Props {
  startup: Startup;
  index: number;
  selected: boolean;
  onSelect: () => void;
  onOpen: () => void;
  onNewSession: () => void;
  onReport: () => void;
  onDelete: () => void;
}

export function StartupCard({ startup, index, selected, onSelect, onOpen, onNewSession, onReport, onDelete }: Props) {
  const pitch = pitchOnly(startup.description);
  const reached = STAGE_ORDER.indexOf(startup.stage);

  return (
    <motion.article
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0, rotate: index % 2 ? 0.5 : -0.5 }}
      whileHover={{ scale: 1.02, y: -4 }}
      transition={{ delay: index * 0.03 }}
      className="flex flex-col rounded-2xl border-2 border-black bg-paper p-7 shadow-sketch-lg"
    >
      <div className="mb-4 flex items-start justify-between">
        <div className="flex items-center gap-3">
          <input type="checkbox" checked={selected} onChange={onSelect} aria-label={`Select ${startup.name}`} className="size-5 accent-black" />
          <span
            className="rounded-full px-3 py-1 text-base font-bold text-black capitalize"
            style={{ background: STAGE_COLORS[startup.stage] ?? STAGE_COLORS.idea }}
          >
            {startup.stage}
          </span>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={onDelete} title="Delete startup" aria-label={`Delete ${startup.name}`} className="text-xl">
            🗑️
          </button>
          <span className={`text-2xl font-extrabold ${scoreColor(startup.validation_score)}`}>
            {startup.validation_score > 0 ? `${startup.validation_score}/100` : '—'}
          </span>
        </div>
      </div>

      <h2 className="mb-2 text-3xl font-extrabold break-words">{startup.name}</h2>
      <p className="mb-4 grow text-lg break-words text-black/60">
        {pitch.slice(0, PREVIEW_LENGTH)}
        {pitch.length > PREVIEW_LENGTH && '...'}
      </p>

      <div className="mb-4 flex gap-1">
        {STAGE_ORDER.map((stage, position) => (
          <div key={stage} title={stage} className={`h-1 flex-1 rounded ${position <= reached ? 'bg-black' : 'bg-black/10'}`} />
        ))}
      </div>

      <div className="flex flex-wrap justify-between gap-2 text-base text-black/50">
        <span>🏭 {startup.industry}</span>
        <span>
          📅 {startup.meeting_count} meeting{startup.meeting_count === 1 ? '' : 's'}
        </span>
        <span>👥 {startup.executives.length} execs</span>
      </div>

      <div className="mt-4 space-y-3">
        <button onClick={onNewSession} className="btn btn-dark w-full text-xl">
          Launch New Session
        </button>
        <div className="flex gap-3">
          <button onClick={onOpen} className="btn flex-1">
            Open
          </button>
          {startup.validation_score > 0 && (
            <button onClick={onReport} className="btn flex-1">
              Report
            </button>
          )}
        </div>
      </div>
    </motion.article>
  );
}
