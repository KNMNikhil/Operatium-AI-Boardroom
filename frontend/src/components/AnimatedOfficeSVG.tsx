import { useEffect, useMemo, useRef, useState, type MouseEvent } from 'react';
import officeUrl from '../assets/OFFICE-FINAL.svg?url';
import { useMeetingStore } from '../store/useMeetingStore';
import './AnimatedOfficeSVG.css';

// Group ids in the exported artwork contain these fragments.
const DESKS = [
  { match: 'CEO', role: 'CEO' },
  { match: 'CTO', role: 'CTO', exclude: 'VECTOR' },
  { match: 'MANAGER', role: 'Product Manager' },
  { match: 'DESIGNER', role: 'Product Designer' },
  { match: 'GROWTH', role: 'Growth & Marketing' },
  { match: 'FINANCE', role: 'Finance & Operations' },
  { match: 'INVESTOR', role: 'Investor & Risk Advisor' },
];

let artwork: Promise<string> | null = null;

// Fetched rather than bundled: the drawing is over a megabyte. It has to be inline for its groups to animate.
const loadArtwork = () =>
  (artwork ??= fetch(officeUrl)
    .then((response) => response.text())
    .then((svg) =>
      svg
        .replace(/<svg\s+([^>]*?)width="[^"]*"\s+([^>]*?)height="[^"]*"/, '<svg $1 $2')
        .replace(/<title>.*?<\/title>/gi, ''),
    ));

const escapeMarkup = (text: string) =>
  text.replace(/[&<>"']/g, (char) => `&#${char.charCodeAt(0)};`);

const deskFor = (id: string) => {
  const upper = id.toUpperCase();
  return DESKS.find((desk) => upper.includes(desk.match) && !(desk.exclude && upper.includes(desk.exclude)));
};

export function AnimatedOfficeSVG() {
  const container = useRef<HTMLDivElement>(null);
  const startupName = useMeetingStore((state) => state.details?.startup.name);
  const speaker = useMeetingStore((state) => state.live?.executive);
  const [indicator, setIndicator] = useState<{ role: string; x: number; y: number } | null>(null);
  const [tooltip, setTooltip] = useState<{ role: string; x: number; y: number } | null>(null);

  const [baseSvg, setBaseSvg] = useState('');

  useEffect(() => {
    loadArtwork().then(setBaseSvg);
  }, []);

  // The name is user input going into raw markup, so it must be escaped.
  const markup = useMemo(
    () => ({ __html: baseSvg.replace(/APP-NAME/g, () => escapeMarkup(startupName ?? 'YOUR APP')) }),
    [baseSvg, startupName],
  );

  useEffect(() => {
    if (!speaker) return;
    const place = () => {
      const groups = Array.from(container.current?.querySelectorAll('g[id]') ?? []);
      const desk = groups.find((group) => deskFor(group.id)?.role === speaker);
      if (!desk) return;
      const box = desk.getBoundingClientRect();
      setIndicator({ role: speaker, x: box.left + box.width / 2, y: box.top - 10 });
    };
    const timer = setTimeout(place, 50);
    window.addEventListener('resize', place);
    return () => {
      clearTimeout(timer);
      window.removeEventListener('resize', place);
    };
  }, [speaker, baseSvg]);

  const handleMouseMove = (event: MouseEvent) => {
    let element: Element | null = event.target as Element;
    while (element && element !== container.current) {
      const desk = element.id ? deskFor(element.id) : undefined;
      if (desk) {
        setTooltip({ role: desk.role, x: event.clientX, y: event.clientY - 40 });
        return;
      }
      element = element.parentElement;
    }
    setTooltip(null);
  };

  return (
    <>
      <div
        ref={container}
        className={`animated-office-container ${startupName ? 'idea-building' : ''}`}
        onMouseMove={handleMouseMove}
        onMouseLeave={() => setTooltip(null)}
        dangerouslySetInnerHTML={markup}
      />
      {indicator && indicator.role === speaker && (
        <div className="pointer-events-none fixed z-10 -translate-x-1/2 -translate-y-full" style={{ left: indicator.x, top: indicator.y }}>
          <div className="typing-indicator">
            <span />
            <span />
            <span />
          </div>
        </div>
      )}
      {tooltip && (
        <div className="role-tooltip pointer-events-none fixed z-40 -translate-x-1/2" style={{ left: tooltip.x, top: tooltip.y }}>
          {tooltip.role}
        </div>
      )}
    </>
  );
}
