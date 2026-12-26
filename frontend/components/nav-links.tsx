"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function NavLinks({ links }: { links: { href: string; text: string }[] }) {
  const pathname = usePathname();
  return (
    <ul className="flex gap-1">
      {links.map(({ href, text }) => (
        <li key={href}>
          <Link
            href={href}
            aria-current={pathname === href ? "page" : undefined}
            // The brackets are always there, so the links do not move when the page changes.
            className="bracketed inline-flex h-10 items-center gap-1 px-1 font-medium whitespace-nowrap not-aria-[current=page]:before:invisible not-aria-[current=page]:after:invisible hover:text-link aria-[current=page]:text-link sm:px-1.5"
          >
            {text}
          </Link>
        </li>
      ))}
    </ul>
  );
}
