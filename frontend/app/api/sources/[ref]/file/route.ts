import { ApiError, apiRequest } from "@/lib/api";

const PASSED_ON = ["Content-Type", "Content-Disposition", "Content-Length"];

export async function GET(_request: Request, { params }: RouteContext<"/api/sources/[ref]/file">) {
  const { ref } = await params;
  try {
    const response = await apiRequest(`/sources/${encodeURIComponent(ref)}/file`);
    const headers = new Headers({
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
    });
    for (const name of PASSED_ON) {
      const value = response.headers.get(name);
      if (value) headers.set(name, value);
    }
    return new Response(response.body, { status: response.status, headers });
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return Response.json({ detail: error.message }, { status: error.status });
  }
}
