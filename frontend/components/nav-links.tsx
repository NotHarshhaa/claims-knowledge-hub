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
            className="inline-flex h-12 items-center border-b-2 border-transparent px-2 text-sm font-medium whitespace-nowrap text-muted-foreground hover:text-foreground aria-[current=page]:border-primary aria-[current=page]:text-foreground sm:px-3"
          >
            {text}
          </Link>
        </li>
      ))}
    </ul>
  );
}
