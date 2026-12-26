const TONES = {
  neutral: "border-foreground/45 text-foreground",
  agree: "border-agree bg-agree-soft text-agree",
  caution: "border-ember bg-caution-soft text-caution",
  conflict: "border-caution bg-caution text-bone",
};

export type Tone = keyof typeof TONES;

/** A stamped label. One or two words: capitals are hard to read beyond that. */
export function Tag({ tone = "neutral", children }: { tone?: Tone; children: React.ReactNode }) {
  return (
    <span
      className={`stamp inline-flex h-5.5 w-fit shrink-0 items-center rounded-sm border-[0.5px] px-1.5 whitespace-nowrap ${TONES[tone]}`}
    >
      {children}
    </span>
  );
}
