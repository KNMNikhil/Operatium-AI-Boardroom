import type { ReportContent } from '../services/api';

export const TERM_PATTERN = /\[\[([^[\]|]+)\|([^[\]]+)\]\]/g;

const plain = (text: string) => text.replace(TERM_PATTERN, '$1 ($2)');

const section = (title: string, body?: string) => (body?.trim() ? `## ${title}\n\n${plain(body.trim())}` : '');

const list = (title: string, items?: string[]) => section(title, items?.map((item) => `- ${item}`).join('\n'));

export function reportToMarkdown(name: string, content: ReportContent): string {
  return [
    `# ${name}: Meeting Report`,
    `Validation Score: ${content.validation_score ?? 0}/100`,
    section('Elevator Pitch', content.elevator_pitch),
    list('Scorecard', Object.entries(content.dashboard ?? {}).map(([metric, score]) => `${metric}: ${score}/10`)),
    list('Key Decisions', content.decisions),
    list('Strengths', content.strengths),
    list('Risks', content.risks),
    list('Recommendations', content.recommendations),
    list('Immediate Next Steps', content.next_steps),
    list('Assumptions', content.assumptions),
    list('Kill Criteria', content.kill_criteria),
    section('Burn Rate and Runway', content.burn_rate_calc),
    section('Customer Interview Playbook', content.interview_playbook),
    section('Competitive Threats', content.competitor_threats),
    section('Q&A', content.qa_history?.map((qa) => `**Q: ${qa.question}**\n\n${qa.answer}`).join('\n\n')),
    section('Executive Blueprints', Object.entries(content.analysis ?? {}).map(([role, text]) => `### ${role}\n\n${text}`).join('\n\n')),
  ]
    .filter(Boolean)
    .join('\n\n');
}

const fileStem = (name: string) => `${name.trim().replace(/[^\p{L}\p{N}]+/gu, '_')}_Report`;

export function downloadMarkdown(name: string, content: ReportContent) {
  const url = URL.createObjectURL(new Blob([reportToMarkdown(name, content)], { type: 'text/markdown' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = `${fileStem(name)}.md`;
  link.click();
  URL.revokeObjectURL(url);
}

/** Uses the browser's print dialog, which offers "Save as PDF" and keeps the text selectable. */
export function printReport(name: string) {
  const previousTitle = document.title;
  document.title = fileStem(name);
  window.print();
  document.title = previousTitle;
}
