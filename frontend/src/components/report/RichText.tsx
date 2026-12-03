import ReactMarkdown, { type Components } from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { TERM_PATTERN } from '../../utils/reportExport';

const TERM_LINK = '#term';

// The board marks jargon as [[Term|explanation]]; carry it through Markdown as a titled link.
const markTerms = (text: string) =>
  text.replace(TERM_PATTERN, (_, term: string, explanation: string) =>
    `[${term}](${TERM_LINK} "${explanation.replace(/"/g, "'")}")`,
  );

const components: Components = {
  a: ({ href, title, children }) =>
    href === TERM_LINK ? (
      <span tabIndex={0} className="group relative cursor-help border-b-[3px] border-dotted border-blue-600 font-bold text-blue-900 hover:bg-blue-100">
        {children}
        <span role="tooltip" className="pointer-events-none invisible absolute bottom-full left-1/2 z-20 mb-2 block w-72 -translate-x-1/2 rounded-lg bg-slate-900 p-3 text-base font-normal text-white shadow-lg group-hover:visible group-focus:visible print:hidden">
          {title}
        </span>
      </span>
    ) : (
      <a href={href} target="_blank" rel="noreferrer" className="underline">
        {children}
      </a>
    ),
};

const inlineComponents: Components = { ...components, p: ({ children }) => <>{children}</> };

export function RichText({ text, inline = false }: { text: string; inline?: boolean }) {
  const markdown = (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={inline ? inlineComponents : components}>
      {markTerms(text)}
    </ReactMarkdown>
  );
  return inline ? markdown : <div className="prose prose-lg max-w-none text-black prose-headings:text-black prose-strong:text-black">{markdown}</div>;
}
