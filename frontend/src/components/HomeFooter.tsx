import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';

const QUOTES = [
  '“The best way to predict the future is to create it.” — Peter Drucker',
  '“Ideas are cheap. Execution is everything.” — Chris Sacca',
  '“If you\'re not embarrassed by the first version of your product, you\'ve launched too late.” — Reid Hoffman',
  '“Move fast and break things.” — Mark Zuckerberg',
  '“Timing, perseverance, and ten years of trying will eventually make you look like an overnight success.” — Biz Stone',
  '“Don\'t find customers for your products, find products for your customers.” — Seth Godin',
  '“It\'s not about ideas. It\'s about making ideas happen.” — Scott Belsky',
  '“Risk more than others think is safe. Dream more than others think is practical.” — Howard Schultz',
];

export function HomeFooter() {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setIndex((current) => (current + 1) % QUOTES.length), 8000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="absolute bottom-24 left-1/2 w-full max-w-2xl -translate-x-1/2 px-4 sm:bottom-8">
      <div className="relative flex min-h-20 rotate-1 items-center justify-center overflow-hidden rounded-lg border-2 border-black bg-paper p-4 shadow-sketch">
        <AnimatePresence mode="wait">
          <motion.p
            key={index}
            initial={{ y: 20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: -20, opacity: 0 }}
            transition={{ duration: 0.5, ease: 'easeInOut' }}
            className="w-full px-4 text-center text-lg leading-tight font-bold md:text-xl"
          >
            {QUOTES[index]}
          </motion.p>
        </AnimatePresence>
      </div>
    </div>
  );
}
