import { apiRequest } from "@/lib/api";
import { clearToken, getToken } from "@/lib/session";

/**
 * Ends the session. The sign-out button posts here as a plain form, so the browser loads the
 * login page afresh. Next.js keeps visited pages in memory, and without a full page load the
 * claims this person opened would stay in the tab for whoever uses it next.
 */
export async function POST(request: Request) {
  // Browsers leave the cookie out of requests from other sites, so those cannot sign anyone out.
  if (await getToken()) {
    if (new URL(request.url).searchParams.has("everywhere")) {
      const response = await apiRequest("/auth/sign-out-everywhere", { method: "POST" });
      if (!response.ok && response.status !== 401) {
        return new Response("Signing out failed. Go back and try again.", { status: 502 });
      }
    }
    await clearToken();
  }
  return new Response(null, { status: 303, headers: { Location: "/login" } });
}
