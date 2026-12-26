/**
 * The logo: a C for claims that holds two lines from the similarity plot. Both start in the
 * same place, but one ends in a solid point and the other in a hollow one.
 * The browser icons in the app folder use a heavier version of the same drawing.
 */
export function LogoMark({ className = "size-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" fill="none" strokeLinecap="round" aria-hidden="true" className={`shrink-0 ${className}`}>
      <path d="M40.3 50.2A22 22 0 1 1 40.3 13.8" stroke="currentColor" strokeWidth="7" />
      <path d="M22 25.5H48M22 38.5H35" className="stroke-emerald" strokeWidth="4" />
      <circle cx="53" cy="25.5" r="6" className="fill-emerald" />
      <circle cx="40.5" cy="38.5" r="4.25" className="stroke-emerald" strokeWidth="3.5" />
    </svg>
  );
}
