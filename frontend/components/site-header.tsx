import Link from "next/link";
import { LogoMark } from "@/components/logo";
import { NavLinks } from "@/components/nav-links";
import { ApiError, getProfile } from "@/lib/api";
import { label } from "@/lib/format";
import { isAdmin, isSupervisor } from "@/lib/roles";

export async function SiteHeader() {
  const profile = await getProfile().catch((error: unknown) => {
    // The page below explains what went wrong. Redirects still have to go through.
    if (error instanceof ApiError) return null;
    throw error;
  });
  const home = (
    <Link
      href="/"
      className="flex h-10 items-center gap-2 text-[0.8125rem] font-medium tracking-[0.05em] uppercase sm:gap-2.5 sm:text-sm"
    >
      <LogoMark className="size-6 sm:size-7" />
      Claims Knowledge Hub
    </Link>
  );
  if (!profile) return <HeaderField>{home}</HeaderField>;
  const links = [
    { href: "/", text: "Open claims" },
    { href: "/resolved", text: "Resolved claims" },
    ...(isSupervisor(profile)
      ? [
          { href: "/insights", text: "Insights" },
          { href: "/audit", text: "Audit log" },
        ]
      : []),
    ...(isAdmin(profile) ? [{ href: "/users", text: "Accounts" }] : []),
    // On a wider screen the person's name leads there.
    { href: "/account", text: "Your account", className: "sm:hidden" },
  ];
  return (
    <HeaderField>
      {home}
      <nav aria-label="Main" className="order-3 -mx-1 w-full overflow-x-auto lg:order-none lg:w-auto">
        <NavLinks links={links} />
      </nav>
      <div className="ml-auto flex items-center gap-4">
        <Link
          href="/account"
          className="hidden h-10 items-center decoration-dotted underline-offset-4 hover:underline sm:flex"
        >
          {profile.full_name}
          <span className="hidden text-muted-foreground xl:inline">
            &nbsp;· {label(profile.role)}
          </span>
        </Link>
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
    <header className="green-field px-4 py-3 sm:px-6 sm:py-4 print:hidden">
      <div className="mx-auto flex min-h-13 max-w-308 flex-wrap items-center gap-x-3 border border-charcoal bg-background px-4 sm:gap-x-8 sm:py-1.5">
        {children}
      </div>
    </header>
  );
}
