/** Announces the result of a form to everyone, including screen reader users. */
export function FormStatus({ error, success }: { error?: string; success?: string }) {
  return (
    <div aria-live="polite">
      {error && (
        <p className="rounded-md border border-conflict/25 bg-conflict-soft px-3 py-2 text-sm text-conflict">
          {error}
        </p>
      )}
      {success && (
        <p className="rounded-md border border-agree/25 bg-agree-soft px-3 py-2 text-sm text-agree">
          {success}
        </p>
      )}
    </div>
  );
}
