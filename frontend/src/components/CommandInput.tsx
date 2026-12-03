import { useEffect, useState, type FormEvent } from 'react';
import type { Phase } from '../store/useMeetingStore';

interface Props {
  phase: Phase;
  isGeneratingReport: boolean;
  onSubmit: (question: string) => void;
  onGenerateReport: () => void;
}

const MIN_LENGTH = 2;

export function CommandInput({ phase, isGeneratingReport, onSubmit, onGenerateReport }: Props) {
  const [input, setInput] = useState('');
  const [warning, setWarning] = useState('');

  useEffect(() => {
    if (!warning) return;
    const timer = setTimeout(() => setWarning(''), 3500);
    return () => clearTimeout(timer);
  }, [warning]);

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (phase === 'talking') {
      setWarning('The board has the floor. You can ask once they finish.');
      return;
    }
    if (phase === 'interrupted') {
      setWarning('The meeting was interrupted. Resume or end it first.');
      return;
    }
    if (phase === 'idle' || input.trim().length < MIN_LENGTH) return;
    onSubmit(input.trim());
    setInput('');
  };

  return (
    <div className="absolute bottom-24 left-1/2 z-20 flex w-full max-w-2xl -translate-x-1/2 items-start justify-center gap-3 px-4 sm:bottom-8">
      {warning && (
        <div role="alert" className="fixed top-8 left-1/2 z-50 -translate-x-1/2 rounded-lg border-2 border-black bg-red-700 px-6 py-3 text-lg font-bold text-white shadow-sketch">
          {warning}
        </div>
      )}
      <div className="flex-1">
        <form onSubmit={handleSubmit} className="flex w-full -rotate-1 items-center gap-3 rounded-lg border-2 border-black bg-paper p-2 shadow-sketch">
          <input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            maxLength={3000}
            placeholder="Type your answer or follow-up question..."
            aria-label="Question for the board"
            className="min-w-0 flex-1 bg-transparent px-2 py-2 text-xl outline-none placeholder:text-black/50"
          />
          <button type="submit" className="btn">
            Send
          </button>
        </form>
        <div className="mt-2 mr-2 text-right text-sm text-black/50">Max 3,000 characters</div>
      </div>
      {phase === 'open' && (
        <button onClick={onGenerateReport} disabled={isGeneratingReport} className="btn mt-2 shrink-0">
          {isGeneratingReport ? 'Generating...' : 'Generate Report'}
        </button>
      )}
    </div>
  );
}
