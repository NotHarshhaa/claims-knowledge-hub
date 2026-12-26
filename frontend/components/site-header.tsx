import Link from "next/link";
import { NavLinks } from "@/components/nav-links";
import { getProfile } from "@/lib/api";
import { label } from "@/lib/format";

export async function SiteHeader() {
  const profile = await getProfile();
  const links = [
    { href: "/", text: "Open claims" },
    { href: "/resolved", text: "Resolved claims" },
    ...(profile.role === "adjuster" ? [] : [{ href: "/audit", text: "Audit log" }]),
  ];
  return (
    <HeaderField>
      <Link href="/" className="font-stamp flex h-10 items-center text-sm tracking-[0.05em] uppercase">
        Claims Knowledge Hub
      </Link>
      <nav aria-label="Main" className="order-3 -mx-1 w-full overflow-x-auto lg:order-none lg:w-auto">
        <NavLinks links={links} />
      </nav>
      <div className="ml-auto flex items-center gap-4">
        <span className="hidden sm:inline">
          {profile.full_name}
          <span className="text-muted-foreground"> · {label(profile.role)}</span>
        </span>
        <form action="/api/sign-out" method="post">
          <button type="submit" className="text-link-bracketed h-10 whitespace-nowrap">
            Sign out
          </button>
        </form>
      </div>
    </HeaderField>
  );
}

/** A paper strap laid across the green field. Without children it holds the space while loading. */
export function HeaderField({ children }: { children?: React.ReactNode }) {
  return (
    <header className="green-field px-4 py-3 sm:px-6 sm:py-4">
      <div className="mx-auto flex min-h-13 max-w-308 flex-wrap items-center gap-x-8 border border-charcoal bg-background px-4 sm:py-1.5">
        {children}
      </div>
    </header>
  );
}
