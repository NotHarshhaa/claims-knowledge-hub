import { ApiError, apiRequest } from "@/lib/api";

/** Downloads the audit log. The filters are passed on as they are, and the API checks them. */
export async function GET(request: Request) {
  try {
    const response = await apiRequest(`/audit/export${new URL(request.url).search}`);
    if (!response.ok) {
      return new Response("The audit log could not be downloaded.", { status: response.status });
    }
    return new Response(response.body, {
      headers: {
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": 'attachment; filename="audit-log.csv"',
        "Cache-Control": "no-store",
      },
    });
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return new Response(error.message, { status: error.status });
  }
}
