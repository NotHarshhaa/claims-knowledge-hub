import { AxisRule } from "@/components/section";

export function PageTitle({
  title,
  note,
  above,
  action,
}: {
  title: string;
  note?: React.ReactNode;
  above?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="mb-8">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
        <div className="min-w-0">
          {above && <div className="mb-3 flex flex-wrap items-center gap-2">{above}</div>}
          <h1 className="text-3xl font-semibold">{title}</h1>
          {note && <p className="mt-2 text-base text-muted-foreground">{note}</p>}
        </div>
        {action}
      </div>
      <AxisRule />
    </div>
  );
}
