import Link from "next/link";
import { formatCount } from "@/lib/format";

export function Pagination({
  page,
  pageSize,
  total,
  path,
  filters,
}: {
  page: number;
  pageSize: number;
  total: number;
  path: string;
  filters: Record<string, string>;
}) {
  const last = Math.max(1, Math.ceil(total / pageSize));
  const first = (page - 1) * pageSize + 1;
  const href = (target: number) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
    if (target > 1) query.set("page", String(target));
    return query.size ? `${path}?${query}` : path;
  };
  return (
    <nav
      aria-label="Pages"
      className="mt-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-2 text-muted-foreground"
    >
      <p>
        {first <= total
          ? `${formatCount(first)} to ${formatCount(Math.min(total, page * pageSize))} of ${formatCount(total)}`
          : `Nothing on this page. There are ${formatCount(total)} in total.`}
      </p>
      {(last > 1 || page > 1) && (
        <div className="flex gap-4">
          {page > 1 && (
            <Link href={href(Math.min(page - 1, last))} className="text-link-bracketed">
              Previous
            </Link>
          )}
          {page < last && (
            <Link href={href(page + 1)} className="text-link-bracketed">
              Next
            </Link>
          )}
        </div>
      )}
    </nav>
  );
}
