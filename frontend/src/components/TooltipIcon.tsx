export function TooltipIcon({ text }: { text: string }) {
  return (
    <span tabIndex={0} aria-label={text} onClick={(event) => event.preventDefault()} className="group relative ml-2 inline-flex">
      <span className="flex size-5 cursor-help items-center justify-center rounded-full border-2 border-current text-xs font-extrabold opacity-70 group-hover:opacity-100">
        i
      </span>
      <span role="tooltip" className="pointer-events-none invisible absolute bottom-full left-1/2 z-50 mb-3 w-72 -translate-x-1/2 rounded-xl bg-black p-4 text-base leading-relaxed font-normal text-white shadow-2xl group-hover:visible group-focus:visible">
        {text}
      </span>
    </span>
  );
}
