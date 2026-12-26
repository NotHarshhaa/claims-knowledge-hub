import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Page not found" };

/** For addresses that match no page. Missing records use the one in (hub). */
export default function PageNotFound() {
  return (
    <main className="mx-auto max-w-prose px-5 py-24">
      <h1 className="text-3xl font-semibold">Page not found</h1>
      <p className="mt-3 text-base">Check the address, or start again from the list of claims.</p>
      <Link href="/" className="text-link-bracketed mt-6 inline-block">
        Go to open claims
      </Link>
    </main>
  );
}
