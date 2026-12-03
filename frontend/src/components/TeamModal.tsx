import { motion } from 'framer-motion';
import { EXECUTIVES } from '../constants/executives';

export function TeamModal({ onClose }: { onClose: () => void }) {
  return (
    <div className="absolute inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onClick={onClose}>
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        onClick={(event) => event.stopPropagation()}
        className="card relative max-h-full w-full max-w-2xl overflow-y-auto bg-paper"
      >
        <button onClick={onClose} aria-label="Close" className="absolute top-4 right-4 text-2xl font-bold hover:opacity-70">
          ✕
        </button>
        <h2 className="mb-6 border-b-2 border-dashed border-black pb-2 text-4xl font-bold">AI Executive Team</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          {EXECUTIVES.map((member) => (
            <div key={member.role} className="-rotate-[0.5deg] rounded-lg border-2 border-black bg-white p-4">
              <div className="text-xl font-bold">{member.role}</div>
              <div className="text-lg opacity-80">{member.title}</div>
            </div>
          ))}
        </div>
      </motion.div>
    </div>
  );
}
