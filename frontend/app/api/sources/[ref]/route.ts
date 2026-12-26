import { ApiError, apiRequest } from "@/lib/api";

/** Lets the source panel load a source without giving the browser an access token. */
export async function GET(_request: Request, { params }: RouteContext<"/api/sources/[ref]">) {
  const { ref } = await params;
  try {
    const response = await apiRequest(`/sources/${encodeURIComponent(ref)}`);
    return new Response(response.body, {
      status: response.status,
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
    });
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return Response.json({ detail: error.message }, { status: error.status });
  }
}
