import { useCallback, useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Link, useNavigate } from 'react-router-dom';
import { NewSessionModal } from '../components/NewSessionModal';
import { StartupCard } from '../components/StartupCard';
import { api, type Startup } from '../services/api';
import { errorMessage } from '../utils/meeting';

export function WorkspacePage() {
  const navigate = useNavigate();
  const [startups, setStartups] = useState<Startup[] | null>(null);
  const [error, setError] = useState('');
  const [isBusy, setBusy] = useState(false);
  const [selected, setSelected] = useState<string[]>([]);
  const [sessionFor, setSessionFor] = useState<string | null>(null);

  const refresh = useCallback(
    () =>
      api
        .listStartups()
        .then(setStartups)
        .catch((reason) => setError(errorMessage(reason))),
    [],
  );

  useEffect(() => {
    refresh();
  }, [refresh]);

  const run = async (failure: string, task: () => Promise<void>) => {
    setBusy(true);
    try {
      await task();
    } catch (reason) {
      alert(`${failure}: ${errorMessage(reason)}`);
    } finally {
      setBusy(false);
    }
  };

  const remove = (ids: string[]) => {
    const what = ids.length === 1 ? 'this startup' : `these ${ids.length} startups`;
    if (!window.confirm(`Delete ${what}? Its meetings and reports go with it.`)) return;
    run('Failed to delete', async () => {
      try {
        await Promise.all(ids.map(api.deleteStartup));
      } finally {
        setSelected([]);
        await refresh();
      }
    });
  };

  const open = (id: string) =>
    run('Failed to open the startup', async () => {
      const [latest] = (await api.getStartup(id)).meetings ?? [];
      if (!latest) throw new Error('It has no meetings yet. Launch a new session.');
      navigate(`/?meetingId=${latest.id}`);
    });

  const openReport = (id: string) =>
    run('Failed to open the report', async () => {
      const [latest] = (await api.getStartup(id)).reports ?? [];
      if (!latest) throw new Error('There is no report yet.');
      navigate(`/report?meetingId=${latest.meeting_id}`);
    });

  const launchSession = (id: string, updates: string) => {
    setSessionFor(null);
    run('Failed to start a new session', async () => {
      const startup = await api.getStartup(id);
      const previous = startup.meetings?.[0];
      const meeting = await api.createMeeting({
        startup_id: id,
        meeting_type: previous?.meeting_type ?? 'full_board',
        executives: previous?.executives ?? startup.executives,
        updates,
      });
      navigate(`/?meetingId=${meeting.id}`);
    });
  };

  const toggle = (id: string) =>
    setSelected((current) => (current.includes(id) ? current.filter((s) => s !== id) : [...current, id]));

  const count = startups?.length ?? 0;

  return (
    <div className="paper min-h-screen">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b-2 border-black/10 px-6 py-6 sm:px-10">
        <div className="flex items-center gap-3">
          <Link to="/" className="btn">
            ← Home
          </Link>
          <div>
            <h1 className="text-3xl font-extrabold">Your Startups</h1>
            <p className="text-lg text-black/50">
              {count} startup{count === 1 ? '' : 's'} in your workspace
            </p>
          </div>
        </div>
        <div className="flex gap-4">
          {selected.length > 0 && (
            <button onClick={() => remove(selected)} className="btn bg-red-600 text-white">
              Delete Selected ({selected.length})
            </button>
          )}
          <Link to="/new" className="btn btn-dark -rotate-1 text-xl">
            + New Startup
          </Link>
        </div>
      </header>

      <main className="p-6 sm:p-10">
        {error && (
          <p role="alert" className="mb-6 rounded-xl border-2 border-red-300 bg-red-50 p-5 text-lg text-red-700">
            ⚠️ {error}
          </p>
        )}

        {!startups && !error && <p className="pt-24 text-center text-3xl font-extrabold">Loading...</p>}

        {startups?.length === 0 && (
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="pt-24 text-center">
            <div className="mb-4 text-7xl">🏛️</div>
            <h2 className="mb-2 text-3xl font-extrabold">No startups yet</h2>
            <p className="mb-8 text-xl text-black/50">Your first idea is waiting to meet the board.</p>
            <Link to="/new" className="btn btn-dark inline-block text-xl">
              Launch Your First Meeting
            </Link>
          </motion.div>
        )}

        <div className="grid grid-cols-[repeat(auto-fill,minmax(min(340px,100%),1fr))] gap-6">
          {startups?.map((startup, index) => (
            <StartupCard
              key={startup.id}
              startup={startup}
              index={index}
              selected={selected.includes(startup.id)}
              onSelect={() => toggle(startup.id)}
              onOpen={() => open(startup.id)}
              onNewSession={() => setSessionFor(startup.id)}
              onReport={() => openReport(startup.id)}
              onDelete={() => remove([startup.id])}
            />
          ))}
        </div>
      </main>

      {isBusy && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-paper/80 text-3xl font-extrabold">Working...</div>
      )}
      {sessionFor && <NewSessionModal onCancel={() => setSessionFor(null)} onLaunch={(updates) => launchSession(sessionFor, updates)} />}
    </div>
  );
}
