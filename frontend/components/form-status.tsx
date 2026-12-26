/** Announces the result of a form to everyone, including screen reader users. */
export function FormStatus({ error, success }: { error?: string; success?: string }) {
  return (
    <div aria-live="polite">
      {error && (
        <p className="rounded-lg border-[0.5px] border-ember bg-caution-soft px-3 py-2 text-caution">
          {error}
        </p>
      )}
      {success && (
        <p className="rounded-lg border-[0.5px] border-agree bg-agree-soft px-3 py-2 text-agree">
          {success}
        </p>
      )}
    </div>
  );
}
