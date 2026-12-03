import { useState, type ReactNode } from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { api, type Meeting, type Report } from '../../services/api';
import { boardModes, errorMessage } from '../../utils/meeting';
import { downloadMarkdown, printReport } from '../../utils/reportExport';
import { ModeBadges } from '../ModeBadges';
import { RichText } from './RichText';

const PIVOT_BELOW = 40;

interface Props {
  report: Report;
  meeting?: Meeting;
  startupName: string;
  backLabel: string;
  onBack: () => void;
  onExit: () => void;
}

function Card({ title, className = 'bg-white', children }: { title: string; className?: string; children: ReactNode }) {
  return (
    <section className={`card break-inside-avoid ${className}`}>
      <h2 className="mb-6 text-3xl font-bold underline decoration-wavy">{title}</h2>
      {children}
    </section>
  );
}

function Bullets({ items, marker, markerClass }: { items?: string[]; marker: string; markerClass: string }) {
  if (!items?.length) return <p className="italic opacity-60">Nothing recorded.</p>;
  return (
    <ul className="space-y-3 text-xl">
      {items.map((item, index) => (
        <li key={index} className="flex gap-3">
          <span className={`font-bold ${markerClass}`}>{marker}</span>
          <span>
            <RichText text={item} inline />
          </span>
        </li>
      ))}
    </ul>
  );
}

export function ReportView({ report, meeting, startupName, backLabel, onBack, onExit }: Props) {
  const navigate = useNavigate();
  const [isPivoting, setPivoting] = useState(false);
  const content = report.content;
  const score = content.validation_score ?? 0;

  const prose = [
    { title: 'Burn Rate & Runway', text: content.burn_rate_calc, tint: 'bg-green-50' },
    { title: 'Customer Interview Playbook', text: content.interview_playbook, tint: 'bg-blue-50' },
    { title: 'Competitive Threats', text: content.competitor_threats, tint: 'bg-purple-50' },
  ].filter((block) => block.text);

  const pivot = async () => {
    setPivoting(true);
    try {
      const { meeting_id } = await api.pivotMeeting(report.meeting_id);
      navigate(`/?meetingId=${meeting_id}`);
    } catch (error) {
      alert(`Failed to pivot: ${errorMessage(error)}`);
      setPivoting(false);
    }
  };

  return (
    <motion.main
      initial={{ opacity: 0, y: 30 }}
      animate={{ opacity: 1, y: 0 }}
      className="paper h-screen overflow-y-auto p-4 sm:p-8 print:h-auto print:transform-none! print:overflow-visible print:p-0 print:opacity-100!"
    >
      <div className="mx-auto max-w-6xl space-y-8 pb-16 print:pr-2 print:pb-0">
        <button onClick={onBack} className="btn bg-white print:hidden">
          ← {backLabel}
        </button>

        <header className="space-y-4 text-center">
          <h1 className="text-5xl font-bold">Meeting Report</h1>
          <div className="text-2xl">
            Startup Name: <span className="font-bold">{startupName}</span>
          </div>
          <div className="text-2xl">
            Validation Score: <span className="text-3xl font-bold">{score} / 100</span>
          </div>
          <div>
            <ModeBadges modes={boardModes(meeting)} />
          </div>
          {content.elevator_pitch && (
            <div className="card mx-auto max-w-3xl rotate-[0.5deg] bg-orange-100">
              <h2 className="mb-2 text-2xl font-bold tracking-widest text-black/70 uppercase">Elevator Pitch</h2>
              <p className="text-2xl leading-snug font-bold">
                <RichText text={content.elevator_pitch} inline />
              </p>
            </div>
          )}
        </header>

        <div className="grid gap-8 lg:grid-cols-2">
          <Card title="Meeting Decisions">
            <Bullets items={content.decisions} marker="✓" markerClass="text-green-600" />
          </Card>

          <Card title="Executive Summary">
            <dl className="mb-8 grid gap-4 text-xl sm:grid-cols-2">
              {Object.entries(content.dashboard ?? {}).map(([metric, value]) => (
                <div key={metric} className="flex justify-between gap-2 border-b-2 border-dashed border-black/20 pb-2">
                  <dt>{metric}</dt>
                  <dd className="font-bold whitespace-nowrap">{value} / 10</dd>
                </div>
              ))}
            </dl>
            <div className="space-y-6">
              <div>
                <h3 className="mb-2 text-2xl font-bold">🔥 Strengths</h3>
                <Bullets items={content.strengths} marker="✓" markerClass="text-green-600" />
              </div>
              <div>
                <h3 className="mb-2 text-2xl font-bold">⚠️ Risks</h3>
                <Bullets items={content.risks} marker="!" markerClass="text-red-600" />
              </div>
              <div>
                <h3 className="mb-2 text-2xl font-bold">💡 Recommendations</h3>
                <Bullets items={content.recommendations} marker="→" markerClass="text-blue-600" />
              </div>
            </div>
          </Card>

          {Boolean(content.next_steps?.length) && (
            <Card title="Next 30 Days">
              <Bullets items={content.next_steps} marker="→" markerClass="text-black" />
            </Card>
          )}

          {Boolean(content.assumptions?.length || content.kill_criteria?.length) && (
            <Card title="Assumptions & Kill Criteria" className="bg-red-50">
              <h3 className="mb-3 text-2xl font-bold">🧠 Key Assumptions</h3>
              <Bullets items={content.assumptions} marker="•" markerClass="text-black/50" />
              <h3 className="mt-6 mb-3 text-2xl font-bold">☠️ When to Stop</h3>
              <Bullets items={content.kill_criteria} marker="✕" markerClass="text-red-600" />
            </Card>
          )}

          {prose.map((block) => (
            <Card key={block.title} title={block.title} className={block.tint}>
              <RichText text={block.text!} />
            </Card>
          ))}
        </div>

        {Boolean(content.qa_history?.length) && (
          <Card title="Q&A History">
            <div className="space-y-6">
              {content.qa_history!.map((qa, index) => (
                <div key={index} className="border-l-4 border-black py-2 pl-4">
                  <p className="mb-2 text-xl font-bold">Q: {qa.question}</p>
                  <RichText text={qa.answer} />
                </div>
              ))}
            </div>
          </Card>
        )}

        {Boolean(Object.keys(content.analysis ?? {}).length) && (
          <section className="card">
            <h2 className="mb-6 text-3xl font-bold underline decoration-wavy">Executive Blueprints</h2>
            <div className="space-y-8">
              {Object.entries(content.analysis!).map(([role, text]) => (
                <div key={role} className="border-l-4 border-black py-2 pl-6">
                  <h3 className="mb-3 text-2xl font-bold tracking-wider uppercase">{role}</h3>
                  <RichText text={text} />
                </div>
              ))}
            </div>
          </section>
        )}

        <section className="card text-center print:hidden">
          <h2 className="mb-6 text-3xl font-bold">What would you like to do next?</h2>
          <div className="mx-auto grid max-w-3xl gap-5 sm:grid-cols-2">
            <button onClick={() => downloadMarkdown(startupName, content)} className="btn bg-blue-600 py-4 text-xl text-white">
              📥 Download Report (MD)
            </button>
            <button onClick={() => printReport(startupName)} className="btn bg-red-600 py-4 text-xl text-white">
              📄 Save as PDF
            </button>
            <button onClick={onBack} className="btn btn-dark py-4 text-xl">
              💬 Continue Discussion
            </button>
            <button onClick={onExit} className="btn py-4 text-xl">
              💾 Save and Exit
            </button>
            {score < PIVOT_BELOW && (
              <button onClick={pivot} disabled={isPivoting} className="btn btn-danger border-4 py-4 text-2xl sm:col-span-2">
                {isPivoting ? 'Reworking the idea...' : '🔀 Pivot Idea Automatically'}
              </button>
            )}
          </div>
        </section>
      </div>
    </motion.main>
  );
}
