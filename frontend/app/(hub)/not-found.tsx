import Link from "next/link";

export default function NotFound() {
  return (
    <div className="max-w-prose">
      <h1 className="text-3xl font-semibold">Not found</h1>
      <p className="mt-3 text-base">This record does not exist, or you do not have access to it.</p>
      <Link href="/" className="text-link-bracketed mt-6 inline-block">
        Go to open claims
      </Link>
    </div>
  );
}
