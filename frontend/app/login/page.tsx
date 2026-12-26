import type { Metadata } from "next";
import { SignInForm } from "@/components/sign-in-form";

export const metadata: Metadata = { title: "Sign in" };

export default function LoginPage() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center px-4 py-12">
      <h1 className="text-2xl font-semibold">Claims Knowledge Hub</h1>
      <p className="mt-1 mb-6 text-muted-foreground">
        Sign in to compare new claims with resolved ones.
      </p>
      <div className="rounded-lg border bg-card p-5">
        <SignInForm />
      </div>
    </main>
  );
}
