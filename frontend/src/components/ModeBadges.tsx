import type { BoardModes } from '../utils/meeting';

export function ModeBadges({ modes }: { modes: BoardModes }) {
  const badges = [
    { on: modes.sharkTank, label: 'SHARK TANK', style: 'bg-red-500 text-white' },
    { on: modes.investorLens, label: 'INVESTOR LENS', style: 'bg-yellow-500 text-black' },
    { on: modes.redTeam, label: 'RED TEAM', style: 'bg-red-900 text-white' },
  ].filter((badge) => badge.on);

  if (badges.length === 0) return null;
  return (
    <span className="inline-flex flex-wrap justify-center gap-2">
      {badges.map((badge) => (
        <span key={badge.label} className={`rounded px-2 py-0.5 text-xs font-bold whitespace-nowrap ${badge.style}`}>
          {badge.label}
        </span>
      ))}
    </span>
  );
}
