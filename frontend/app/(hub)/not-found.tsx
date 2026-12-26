import Link from "next/link";

export default function NotFound() {
  return (
    <div className="max-w-prose">
      <h1 className="text-2xl font-semibold">Not found</h1>
      <p className="mt-2">This record does not exist, or you do not have access to it.</p>
      <Link href="/" className="mt-4 inline-block text-primary underline underline-offset-4">
        Go to open claims
      </Link>
    </div>
  );
}
