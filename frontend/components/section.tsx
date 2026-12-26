/** A band of the page. The dotted rule starts at a node, like an axis at its origin. */
export function Section({
  title,
  note,
  mark,
  children,
}: {
  title: string;
  note?: string;
  /** A short count or unit shown in brackets at the far end of the axis. */
  mark?: string;
  children: React.ReactNode;
}) {
  return (
    <section>
      <AxisRule />
      <div className="mt-4 flex flex-wrap items-baseline justify-between gap-x-4">
        <h2 className="text-xl font-semibold">{title}</h2>
        {mark && <p className="axis-label bracketed">{mark}</p>}
      </div>
      {note && <p className="mt-0.5 text-muted-foreground">{note}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

export function AxisRule() {
  return (
    <div aria-hidden="true" className="relative border-t border-dotted border-pine">
      <span className="absolute -top-1 left-0 size-[7px] bg-pine" />
      <span className="absolute -top-1 right-0 size-[7px] bg-pine" />
    </div>
  );
}
