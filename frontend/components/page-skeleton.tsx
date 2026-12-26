import { Skeleton } from "@/components/ui/skeleton";

/** Stands in for a whole page, heading included. */
export function PageSkeleton() {
  return (
    <div className="flex flex-col gap-4">
      <Skeleton className="h-8 w-64" />
      <Skeleton className="mb-4 h-4 w-96 max-w-full" />
      <ContentSkeleton />
    </div>
  );
}

/** Stands in for the content below a heading that is already shown. */
export function ContentSkeleton() {
  return (
    <div role="status">
      <span className="sr-only">Loading</span>
      <Skeleton className="h-72 w-full" />
    </div>
  );
}
