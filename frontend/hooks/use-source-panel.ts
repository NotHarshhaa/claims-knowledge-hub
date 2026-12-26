"use client";

import { createContext, useContext } from "react";

/** Opens the side panel that shows a cited source. */
export const SourcePanelContext = createContext<((ref: string) => void) | null>(null);

export function useSourcePanel(): (ref: string) => void {
  const open = useContext(SourcePanelContext);
  if (!open) throw new Error("useSourcePanel must be used inside SourcePanelProvider");
  return open;
}
