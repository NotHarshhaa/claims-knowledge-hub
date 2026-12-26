"use client";

import { DownloadIcon } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { buttonVariants } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { WithdrawForm } from "@/components/withdraw-form";
import { SourcePanelContext } from "@/hooks/use-source-panel";
import { useSource } from "@/hooks/use-source";
import { formatDate, label } from "@/lib/format";

/** Holds the side panel that opens when someone selects a citation. */
export function SourcePanelProvider({ children }: { children: React.ReactNode }) {
  // The ref stays set while the panel closes, so its contents do not vanish early.
  const [ref, setRef] = useState<string | null>(null);
  const [isOpen, setIsOpen] = useState(false);

  function open(next: string) {
    setRef(next);
    setIsOpen(true);
  }

  return (
    <SourcePanelContext value={open}>
      {children}
      <Sheet open={isOpen} onOpenChange={setIsOpen}>
        <SheetContent className="w-full overflow-y-auto sm:max-w-md!">
          <SourceView key={ref} sourceRef={ref} onNavigate={() => setIsOpen(false)} />
        </SheetContent>
      </Sheet>
    </SourcePanelContext>
  );
}

function SourceView({
  sourceRef,
  onNavigate,
}: {
  sourceRef: string | null;
  onNavigate: () => void;
}) {
  const { source, error, isLoading } = useSource(sourceRef);
  return (
    <>
      <SheetHeader className="gap-2 px-6 pt-5 pr-14">
        <SheetDescription className="ref-code bracketed text-foreground">{sourceRef}</SheetDescription>
        <SheetTitle className="text-xl">
          {source?.title ?? (error ? "Source unavailable" : "Loading source")}
        </SheetTitle>
      </SheetHeader>
      <div className="flex flex-col gap-5 px-6 pb-6" aria-busy={isLoading}>
        {isLoading && <Skeleton className="h-32 w-full" />}
        {error && <p role="alert">{error}</p>}
        {source && (
          <>
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
              <dt className="text-muted-foreground">Type</dt>
              <dd>{label(source.evidence_type ?? source.source_type)}</dd>
              {source.dated && (
                <>
                  <dt className="text-muted-foreground">Dated</dt>
                  <dd>{formatDate(source.dated)}</dd>
                </>
              )}
              {source.added_by && (
                <>
                  <dt className="text-muted-foreground">Added by</dt>
                  <dd className="wrap-anywhere">{source.added_by}</dd>
                </>
              )}
              <dt className="text-muted-foreground">Claim</dt>
              <dd>
                <Link
                  href={`/claims/${source.claim_id}`}
                  onClick={onNavigate}
                  className="font-medium text-link underline decoration-dotted underline-offset-4"
                >
                  <span className="font-mono">{source.claim_id}</span> {source.claim_title}
                </Link>
              </dd>
            </dl>
            {source.withdrawn_at && (
              <p className="rounded-lg border-[0.5px] border-ember bg-caution-soft px-3 py-2 text-caution">
                Withdrawn on {formatDate(source.withdrawn_at)} by {source.withdrawn_by}. New analyses
                leave it out.
              </p>
            )}
            <p className="border-t border-dotted border-pine pt-5 text-base whitespace-pre-wrap">
              {source.content || "This file has no text to show. Download it to view it."}
            </p>
            {source.has_file && (
              <a
                href={`/api/sources/${source.ref}/file`}
                className={buttonVariants({ variant: "outline", className: "self-start" })}
              >
                <DownloadIcon aria-hidden="true" className="stroke-[1.25]" />
                Download file
              </a>
            )}
            {source.can_withdraw && <WithdrawForm sourceRef={source.ref} />}
          </>
        )}
      </div>
    </>
  );
}
