interface NotePyramidProps {
  top: string[];
  heart: string[];
  base: string[];
}

interface NoteRowProps {
  label: string;
  notes: string[];
  textColor: string;
  borderColor: string;
  bgColor: string;
}

function NoteRow({ label, notes, textColor, borderColor, bgColor }: NoteRowProps) {
  if (notes.length === 0) return null;
  return (
    <div className="flex items-start gap-3">
      <span className={`mt-0.5 text-xs font-semibold uppercase tracking-wide ${textColor} w-12 shrink-0`}>
        {label}
      </span>
      <div className="flex flex-wrap gap-1.5">
        {notes.map((note, i) => (
          <span
            key={`${i}-${note}`}
            className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${textColor} ${borderColor} ${bgColor}`}
          >
            {note}
          </span>
        ))}
      </div>
    </div>
  );
}

export default function NotePyramid({ top, heart, base }: NotePyramidProps) {
  if (top.length === 0 && heart.length === 0 && base.length === 0) {
    return <p className="text-sm text-gray-400">No note information available.</p>;
  }

  return (
    <div className="space-y-3">
      <NoteRow label="Top" notes={top} textColor="text-amber-600" borderColor="border-amber-200" bgColor="bg-amber-50" />
      <NoteRow label="Heart" notes={heart} textColor="text-rose-600" borderColor="border-rose-200" bgColor="bg-rose-50" />
      <NoteRow label="Base" notes={base} textColor="text-stone-600" borderColor="border-stone-200" bgColor="bg-stone-50" />
    </div>
  );
}
