import { BrowserRouter, Navigate, Route, Routes, useSearchParams } from 'react-router-dom';
import { BoardroomPage } from './pages/BoardroomPage';
import { NewStartupPage } from './pages/NewStartupPage';
import { ReportPage } from './pages/ReportPage';
import { WorkspacePage } from './pages/WorkspacePage';

// Keyed by meeting so moving between meetings starts from a clean page.
function Boardroom() {
  const [params] = useSearchParams();
  const meetingId = params.get('meetingId');
  return <BoardroomPage key={meetingId ?? 'lobby'} meetingId={meetingId} />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Boardroom />} />
        <Route path="/new" element={<NewStartupPage />} />
        <Route path="/workspace" element={<WorkspacePage />} />
        <Route path="/report" element={<ReportPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
