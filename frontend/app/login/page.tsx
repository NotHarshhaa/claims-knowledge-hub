import type { Metadata } from "next";
import { LogoMark } from "@/components/logo";
import { SignInForm } from "@/components/sign-in-form";

export const metadata: Metadata = { title: "Sign in" };

export default function LoginPage() {
  return (
    <div className="green-field flex min-h-dvh items-center justify-center px-5 py-12 sm:px-12">
      <main className="relative w-full max-w-md border border-charcoal bg-background px-8 py-12 sm:px-14 sm:py-16">
        <Rings className="-left-5 sm:-left-7" />
        <Rings className="-right-5 rotate-180 sm:-right-7" />
        <LogoMark className="-ml-0.5 size-14" />
        <h1 className="mt-5 text-3xl font-semibold">Claims Knowledge Hub</h1>
        <p className="mt-3 mb-8 text-base text-muted-foreground">
          Sign in to compare new claims with resolved ones.
        </p>
        <SignInForm />
      </main>
    </div>
  );
}

/** Binder rings that hold the sheet at one edge. */
function Rings({ className }: { className: string }) {
  return (
    <div
      aria-hidden="true"
      className={`pointer-events-none absolute inset-y-14 flex flex-col justify-between ${className}`}
    >
      {[0, 1, 2].map((ring) => (
        <span key={ring} className="flex items-center">
          <span className="z-1 h-2.5 w-8 border border-charcoal bg-bone sm:w-11" />
          <span className="-ml-1.5 h-5 w-4 rounded-full border border-charcoal bg-field" />
        </span>
      ))}
    </div>
  );
}
