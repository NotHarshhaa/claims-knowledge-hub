"use client";

import { useEffect, useState } from "react";
import type { SourceDetail } from "@/types/api";

interface Loaded {
  ref: string;
  source?: SourceDetail;
  error?: string;
}

/** Loads a source. `isLoading` is true until the answer for the current ref arrives. */
export function useSource(ref: string | null) {
  const [loaded, setLoaded] = useState<Loaded | null>(null);

  useEffect(() => {
    if (!ref) return;
    const controller = new AbortController();

    async function load(current: string) {
      try {
        const response = await fetch(`/api/sources/${encodeURIComponent(current)}`, {
          signal: controller.signal,
        });
        const body = await response.json();
        if (response.ok) setLoaded({ ref: current, source: body });
        else setLoaded({ ref: current, error: body.detail ?? "The source could not be loaded." });
      } catch {
        if (!controller.signal.aborted) {
          setLoaded({ ref: current, error: "The source could not be loaded. Try again." });
        }
      }
    }

    void load(ref);
    return () => controller.abort();
  }, [ref]);

  const isCurrent = loaded !== null && loaded.ref === ref;
  return {
    source: isCurrent ? loaded.source : undefined,
    error: isCurrent ? loaded.error : undefined,
    isLoading: ref !== null && !isCurrent,
  };
}
