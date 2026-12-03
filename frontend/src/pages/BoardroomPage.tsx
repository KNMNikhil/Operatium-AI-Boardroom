import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AnimatedOfficeSVG } from '../components/AnimatedOfficeSVG';
import { BoardHeader } from '../components/BoardHeader';
import { CommandInput } from '../components/CommandInput';
import { HomeFooter } from '../components/HomeFooter';
import { MeetingTimeline } from '../components/MeetingTimeline';
import { ReportView } from '../components/report/ReportView';
import { TeamModal } from '../components/TeamModal';
import { useBoardMeeting } from '../hooks/useBoardMeeting';
import { useMeetingStore } from '../store/useMeetingStore';

export function BoardroomPage({ meetingId }: { meetingId: string | null }) {
  const navigate = useNavigate();
  const { ask, reload, endMeeting, generateReport, isGeneratingReport } = useBoardMeeting(meetingId);
  const details = useMeetingStore((state) => state.details);
  const report = useMeetingStore((state) => state.report);
  const phase = useMeetingStore((state) => state.phase);
  const [showReport, setShowReport] = useState(false);
  const [showTeam, setShowTeam] = useState(false);

  const openReport = async () => {
    if (await generateReport()) setShowReport(true);
  };

  if (showReport && report && details) {
    return (
      <ReportView
        report={report}
        meeting={details}
        startupName={details.startup.name}
        backLabel="Return to Room"
        onBack={() => setShowReport(false)}
        onExit={() => navigate('/')}
      />
    );
  }

  return (
    <div className="paper relative h-screen w-screen overflow-hidden">
      <div className="absolute inset-0 flex -translate-y-[5%] items-center justify-center">
        <AnimatedOfficeSVG />
      </div>

      <BoardHeader
        hasReport={Boolean(report) && phase === 'closed'}
        isGeneratingReport={isGeneratingReport}
        onEndMeeting={endMeeting}
        onResume={reload}
        onOpenReport={openReport}
      />
      <MeetingTimeline />

      {meetingId ? (
        <CommandInput
          phase={phase}
          isGeneratingReport={isGeneratingReport}
          onSubmit={ask}
          onGenerateReport={openReport}
        />
      ) : (
        <HomeFooter />
      )}

      <button onClick={() => setShowTeam(true)} className="btn absolute bottom-6 left-6 z-30 -rotate-2 text-xl">
        About Us
      </button>
      {showTeam && <TeamModal onClose={() => setShowTeam(false)} />}
    </div>
  );
}
