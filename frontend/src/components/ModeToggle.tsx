import { TooltipIcon } from './TooltipIcon';

interface Props {
  label: string;
  caption: string;
  help: string;
  color: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function ModeToggle({ label, caption, help, color, checked, onChange }: Props) {
  return (
    <label className="flex flex-1 basis-40 cursor-pointer items-center gap-2">
      <input
        type="checkbox"
        role="switch"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="peer sr-only"
      />
      <span
        className="relative h-6 w-11 shrink-0 rounded-full border-2 border-black bg-black/20 peer-focus-visible:ring-2 peer-focus-visible:ring-black peer-focus-visible:ring-offset-2"
        style={checked ? { backgroundColor: color } : undefined}
      >
        <span className={`absolute top-0.5 left-0.5 size-4 rounded-full border-2 border-black bg-white transition-transform ${checked ? 'translate-x-5' : ''}`} />
      </span>
      <span>
        <span className="flex items-center text-base font-bold" style={checked ? { color } : undefined}>
          {label}
          <TooltipIcon text={help} />
        </span>
        <span className="block text-xs text-black/60">{caption}</span>
      </span>
    </label>
  );
}
