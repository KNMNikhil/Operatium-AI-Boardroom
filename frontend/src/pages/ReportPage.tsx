import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { ReportView } from '../components/report/ReportView';
import { api, type MeetingDetails } from '../services/api';
import { errorMessage } from '../utils/meeting';

export function ReportPage() {
  const navigate = useNavigate();
  const meetingId = useSearchParams()[0].get('meetingId');
  const [meeting, setMeeting] = useState<MeetingDetails | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!meetingId) return;
    api
      .getMeeting(meetingId)
      .then(setMeeting)
      .catch((reason) => setError(errorMessage(reason)));
  }, [meetingId]);

  if (meeting?.report) {
    return (
      <ReportView
        report={meeting.report}
        meeting={meeting}
        startupName={meeting.startup.name}
        backLabel="Back to Boardroom"
        onBack={() => navigate(`/?meetingId=${meeting.id}`)}
        onExit={() => navigate('/workspace')}
      />
    );
  }

  const missing = !meetingId || meeting ? 'There is no report for this meeting yet.' : '';

  return (
    <main className="paper flex h-screen flex-col items-center justify-center gap-6 p-8 text-center">
      <p className="text-2xl font-bold">{error || missing || 'Loading report...'}</p>
      <Link to="/workspace" className="btn">
        ← My Startups
      </Link>
    </main>
  );
}
