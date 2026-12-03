import { createPortal } from 'react-dom';
import { AnimatePresence, motion } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

export function QAModal({ content, onClose }: { content: string; onClose: () => void }) {
  return createPortal(
    <AnimatePresence>
      {content && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="absolute inset-0 bg-black/60 backdrop-blur-md"
          />
          <motion.div
            role="dialog"
            aria-label="Board's insight"
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            className="relative flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-xl border-4 border-black bg-white shadow-sketch-lg"
          >
            <div className="flex items-center justify-between border-b-4 border-black p-4">
              <h2 className="text-3xl font-bold">Board's Insight</h2>
              <button onClick={onClose} aria-label="Close" className="btn bg-white px-3">
                ✕
              </button>
            </div>
            <div className="prose prose-lg max-w-none flex-1 overflow-y-auto p-8 text-black">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>,
    document.body,
  );
}
