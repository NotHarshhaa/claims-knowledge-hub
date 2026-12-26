import Link from "next/link";
import { NavLinks } from "@/components/nav-links";
import { Button } from "@/components/ui/button";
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
    <header className="border-b bg-card">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 px-4 sm:px-6">
        <Link href="/" className="flex h-12 items-center font-semibold">
          Claims Knowledge Hub
        </Link>
        <nav aria-label="Main" className="order-3 -mx-2 w-full overflow-x-auto sm:order-none sm:w-auto">
          <NavLinks links={links} />
        </nav>
        <div className="ml-auto flex items-center gap-3 text-sm">
          <span className="hidden sm:inline">
            {profile.full_name}
            <span className="text-muted-foreground"> · {label(profile.role)}</span>
          </span>
          <form action="/api/sign-out" method="post">
            <Button type="submit" variant="outline" size="sm">
              Sign out
            </Button>
          </form>
        </div>
      </div>
    </header>
  );
}
