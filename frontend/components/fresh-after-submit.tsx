"use client";

import { Fragment, useLayoutEffect, useRef, useState } from "react";

/**
 * Starts its forms afresh when someone leaves the page after sending one of them.
 *
 * Next.js keeps a page as it was for the next visit. That suits a half-written draft, but a
 * form that was sent would come back with its old answers, message or temporary password.
 */
export function FreshAfterSubmit({ children }: { children: React.ReactNode }) {
  const [visit, setVisit] = useState(0);
  const wasSent = useRef(false);

  // This runs when the page is hidden, not only when it is removed.
  useLayoutEffect(
    () => () => {
      if (!wasSent.current) return;
      wasSent.current = false;
      setVisit((count) => count + 1);
    },
    [],
  );

  return (
    <div className="contents" onSubmit={() => (wasSent.current = true)}>
      <Fragment key={visit}>{children}</Fragment>
    </div>
  );
}
