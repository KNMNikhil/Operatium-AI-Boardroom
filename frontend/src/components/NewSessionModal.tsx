import { useState } from 'react';

interface Props {
  onCancel: () => void;
  onLaunch: (updates: string) => void;
}

export function NewSessionModal({ onCancel, onLaunch }: Props) {
  const [updates, setUpdates] = useState('');

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div role="dialog" aria-label="New validation session" className="card w-full max-w-lg bg-paper">
        <h2 className="mb-2 text-3xl font-extrabold">New Validation Session</h2>
        <p className="mb-3 text-lg text-black/60">
          What changed since your last meeting? (e.g. pivoted to B2B, interviewed 10 customers, built an MVP)
        </p>
        <textarea
          autoFocus
          value={updates}
          onChange={(e) => setUpdates(e.target.value)}
          maxLength={3000}
          rows={4}
          aria-label="Updates since the last meeting"
          className="field mb-5 resize-none"
        />
        <div className="flex justify-end gap-3">
          <button onClick={onCancel} className="px-4 py-2 text-lg font-semibold">
            Cancel
          </button>
          <button onClick={() => onLaunch(updates)} className="btn btn-dark">
            Launch Session →
          </button>
        </div>
      </div>
    </div>
  );
}
