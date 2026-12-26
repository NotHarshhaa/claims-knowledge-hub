import { clearToken, getToken } from "@/lib/session";

/**
 * Ends the session. The sign-out button posts here as a plain form, so the browser loads the
 * login page afresh. Next.js keeps visited pages in memory, and without a full page load the
 * claims this person opened would stay in the tab for whoever uses it next.
 */
export async function POST() {
  // Browsers leave the cookie out of requests from other sites, so those cannot sign anyone out.
  if (await getToken()) await clearToken();
  return new Response(null, { status: 303, headers: { Location: "/login" } });
}
