import { Suspense } from "react";
import { HeaderField, SiteHeader } from "@/components/site-header";
import { SourcePanelProvider } from "@/components/source-panel";

export default function HubLayout({ children }: { children: React.ReactNode }) {
  return (
    <SourcePanelProvider>
      <a
        href="#content"
        className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:rounded-lg focus:bg-card focus:p-3"
      >
        Skip to content
      </a>
      <Suspense fallback={<HeaderField />}>
        <SiteHeader />
      </Suspense>
      <main id="content" className="mx-auto max-w-7xl px-4 py-10 sm:px-6 print:max-w-none print:p-0">
        {children}
      </main>
      <footer className="mx-auto max-w-7xl px-4 pt-6 pb-10 text-xs text-muted-foreground sm:px-6 print:hidden">
        This tool supports investigations. Coverage, liability and settlement decisions are made by
        authorized staff.
      </footer>
    </SourcePanelProvider>
  );
}
