import Form from "next/form";
import Link from "next/link";
import { Button } from "@/components/ui/button";

/** A row of filters. They go into the address, so a filtered list can be shared or reloaded. */
export function FilterBar({
  action,
  values,
  children,
}: {
  action: string;
  /** The filters that are set now. The form is redrawn when they change. */
  values: Record<string, string>;
  children: React.ReactNode;
}) {
  const isFiltered = Object.values(values).some(Boolean);
  return (
    <Form
      key={JSON.stringify(values)}
      action={action}
      role="search"
      className="mb-6 flex flex-wrap items-end gap-4"
    >
      {children}
      <div className="flex h-10 items-center gap-4">
        <Button type="submit" variant="outline" size="lg">
          Apply
        </Button>
        {isFiltered && (
          <Link href={action} className="text-link-bracketed">
            Clear
          </Link>
        )}
      </div>
    </Form>
  );
}
