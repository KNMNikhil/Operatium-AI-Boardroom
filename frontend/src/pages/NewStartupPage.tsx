import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { motion } from 'framer-motion';
import { Link, useNavigate } from 'react-router-dom';
import { ModeToggle } from '../components/ModeToggle';
import { TooltipIcon } from '../components/TooltipIcon';
import { EXECUTIVES, RED_TEAM } from '../constants/executives';
import { INDUSTRIES, guessIndustries, matchIndustry } from '../constants/industries';
import { api } from '../services/api';
import { errorMessage } from '../utils/meeting';

const STAGES = ['Idea Stage', 'Pre-Seed', 'Seed', 'Series A+', 'Growth / Expansion', 'Established / Profitable'];
const INDUSTRY_SLOTS = ['Primary (Required)', 'Secondary (Required)', 'Third (Optional)'];

// The server allows 10,000 characters, and the stage and capital notes are appended.
const DESCRIPTION_LIMIT = 9700;
const CAPITAL_LIMIT = 200;

const MODES = [
  {
    key: 'sharkTank',
    label: 'Shark Tank',
    caption: 'Hostile board',
    color: '#ef4444',
    help: 'Every executive drops the polite feedback and hunts for flaws like a skeptical investor.',
  },
  {
    key: 'investorLens',
    label: 'Investor Lens',
    caption: 'VC perspective',
    color: '#059669',
    help: 'Every executive judges the idea on return, market size and exit potential.',
  },
  {
    key: 'redTeam',
    label: 'Red Team',
    caption: "Devil's Advocate",
    color: '#7c3aed',
    help: 'Adds an eighth executive who looks for single points of failure and breaks the echo chamber.',
  },
] as const;

function Field({ label, hint, children }: { label: ReactNode; hint?: ReactNode; children: ReactNode }) {
  return (
    <label className="block flex-1 basis-52">
      <span className="mb-1 flex items-baseline justify-between gap-2 text-lg font-bold">
        <span className="flex items-center">{label}</span>
        {hint && <span className="text-sm font-normal text-black/50">{hint}</span>}
      </span>
      {children}
    </label>
  );
}

export function NewStartupPage() {
  const navigate = useNavigate();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [industries, setIndustries] = useState(['', '', '']);
  const [pickedByHand, setPickedByHand] = useState(false);
  const [stage, setStage] = useState(STAGES[0]);
  const [capital, setCapital] = useState('');
  const [modes, setModes] = useState({ sharkTank: false, investorLens: false, redTeam: false });
  const [executives, setExecutives] = useState(EXECUTIVES.map((executive) => executive.role));
  const [isLaunching, setLaunching] = useState(false);
  const [isClassifying, setClassifying] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const text = description.trim();
    if (pickedByHand || text.length < 20) return;

    let cancelled = false;
    const timer = setTimeout(async () => {
      setClassifying(true);
      try {
        const result = await api.classifyStartup(text);
        const picks = [result.primary, result.secondary, result.tertiary].map(matchIndustry);
        if (!cancelled) setIndustries(picks);
      } catch {
        // Classification is a convenience; the keyword guess stays in place.
      } finally {
        setClassifying(false);
      }
    }, 1200);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [description, pickedByHand]);

  const describe = (text: string) => {
    setDescription(text);
    if (pickedByHand) return;
    const guesses = guessIndustries(text);
    setIndustries((current) => current.map((value, index) => value || guesses.filter((g) => !current.includes(g))[index] || ''));
  };

  const chooseIndustry = (slot: number, value: string) => {
    setPickedByHand(true);
    setIndustries((current) => current.map((existing, index) => (index === slot ? value : existing)));
  };

  const toggleExecutive = (role: string) =>
    setExecutives((current) => (current.includes(role) ? current.filter((r) => r !== role) : [...current, role]));

  const validate = () => {
    if (name.trim().length < 2) return 'Give your startup a name.';
    if (description.trim().length < 10) return 'Describe the idea in at least 10 characters.';
    if (!industries[0] || !industries[1]) return 'Select a primary and a secondary industry.';
    if (executives.length === 0) return 'Select at least one executive.';
    return '';
  };

  const launch = async (event: FormEvent) => {
    event.preventDefault();
    const problem = validate();
    setError(problem);
    if (problem) return;

    setLaunching(true);
    try {
      const existing = await api.listStartups();
      const isDuplicate = existing.some(
        (s) => s.name.toLowerCase() === name.trim().toLowerCase() && s.description.startsWith(description.trim()),
      );
      if (isDuplicate) throw new Error('You already have this startup. Open it from My Startups.');

      const board = modes.redTeam ? [...executives, RED_TEAM] : executives;
      const meetingType = [modes.sharkTank && 'shark_tank', modes.investorLens && 'investor_lens'].filter(Boolean).join(',');

      const startup = await api.createStartup({
        name: name.trim(),
        description: `${description.trim()}\n\n[CAPITAL: ${capital.trim() || 'Unknown'}]\n[STAGE: ${stage}]`,
        industry: industries.filter(Boolean).join(', '),
        executives: board,
      });
      const meeting = await api.createMeeting({
        startup_id: startup.id,
        meeting_type: meetingType || 'full_board',
        executives: board,
      });
      navigate(`/?meetingId=${meeting.id}`);
    } catch (reason) {
      setError(errorMessage(reason));
      setLaunching(false);
    }
  };

  return (
    <main className="paper flex min-h-screen flex-col items-center justify-center gap-6 px-4 py-10">
      <Link to="/" className="btn -rotate-1 self-start">
        ← Back
      </Link>

      <motion.form
        onSubmit={launch}
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        className="card w-full max-w-2xl -rotate-[0.5deg] space-y-5 bg-paper"
      >
        <div>
          <h1 className="text-3xl font-extrabold">Your Startup Idea</h1>
          <p className="text-lg text-black/60">Tell the boardroom what you're building.</p>
        </div>

        <Field label="Startup Name">
          <input value={name} onChange={(e) => setName(e.target.value)} maxLength={100} placeholder="e.g. TravelMind AI" className="field" />
        </Field>

        <Field label="Description" hint={`${description.length} / ${DESCRIPTION_LIMIT}`}>
          <textarea
            value={description}
            onChange={(e) => describe(e.target.value)}
            maxLength={DESCRIPTION_LIMIT}
            rows={4}
            placeholder="e.g. An AI-powered travel planner that builds personalized itineraries..."
            className="field resize-y"
          />
        </Field>

        <fieldset>
          <legend className="mb-1 flex w-full justify-between text-lg font-bold">
            <span>Industry (Select up to 3)</span>
            {isClassifying && <span className="animate-pulse text-sm text-red-500">AI auto-selecting...</span>}
          </legend>
          <div className="flex flex-wrap gap-2">
            {INDUSTRY_SLOTS.map((placeholder, slot) => (
              <select
                key={placeholder}
                aria-label={placeholder}
                value={industries[slot]}
                onChange={(e) => chooseIndustry(slot, e.target.value)}
                className="field flex-1 basis-36 text-base"
              >
                <option value="" disabled={slot < 2}>
                  {placeholder}
                </option>
                {INDUSTRIES.map((industry) => (
                  <option key={industry} value={industry} disabled={industries.includes(industry) && industries[slot] !== industry}>
                    {industry}
                  </option>
                ))}
              </select>
            ))}
          </div>
        </fieldset>

        <div className="flex flex-wrap gap-4">
          <Field
            label={
              <>
                Startup Stage
                <TooltipIcon text="How mature the company is. The board tailors its advice to it." />
              </>
            }
          >
            <select value={stage} onChange={(e) => setStage(e.target.value)} className="field text-base">
              {STAGES.map((option) => (
                <option key={option}>{option}</option>
              ))}
            </select>
          </Field>
          <Field
            label={
              <>
                Capital / Runway
                <TooltipIcon text="Funding you have, including backers or startup programmes. The board factors it in." />
              </>
            }
          >
            <input
              value={capital}
              onChange={(e) => setCapital(e.target.value)}
              maxLength={CAPITAL_LIMIT}
              placeholder="e.g. $50k from friends and family"
              className="field text-base"
            />
          </Field>
        </div>

        <fieldset>
          <legend className="mb-2 text-lg font-bold">Your Board</legend>
          <div className="flex flex-wrap gap-2">
            {EXECUTIVES.map(({ role, focus }) => {
              const selected = executives.includes(role);
              return (
                <button
                  key={role}
                  type="button"
                  title={focus}
                  aria-pressed={selected}
                  onClick={() => toggleExecutive(role)}
                  className={`rounded-full border-2 border-black px-3 py-1 text-sm font-bold ${selected ? 'bg-black text-paper' : 'opacity-60'}`}
                >
                  {role}
                </button>
              );
            })}
          </div>
        </fieldset>

        <div className="flex flex-wrap gap-4">
          {MODES.map(({ key, ...mode }) => (
            <ModeToggle key={key} {...mode} checked={modes[key]} onChange={(on) => setModes((current) => ({ ...current, [key]: on }))} />
          ))}
        </div>

        {error && (
          <p role="alert" className="text-base text-red-700">
            {error}
          </p>
        )}

        <button type="submit" disabled={isLaunching} className="btn btn-dark w-full py-3 text-xl">
          {isLaunching ? 'Calling the board...' : 'Launch Meeting →'}
        </button>
      </motion.form>
    </main>
  );
}
