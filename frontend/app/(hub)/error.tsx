"use client";

import { useRouter } from "next/navigation";
import { startTransition } from "react";
import { Button } from "@/components/ui/button";

export default function ErrorPage({ reset }: { reset: () => void }) {
  const router = useRouter();

  function retry() {
    startTransition(() => {
      router.refresh();
      reset();
    });
  }

  return (
    <div role="alert" className="max-w-prose">
      <h1 className="text-3xl font-semibold">This page could not be loaded</h1>
      <p className="mt-3 text-base">
        The claims service may be unavailable. Your saved work is not affected.
      </p>
      <Button onClick={retry} size="lg" className="mt-6">
        Try again
      </Button>
    </div>
  );
}
