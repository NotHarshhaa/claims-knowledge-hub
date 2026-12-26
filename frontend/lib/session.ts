import "server-only";
import { cookies } from "next/headers";

const COOKIE = "ckh_session";

// HTTPS only in production. Set SESSION_COOKIE_SECURE=false to run a production build
// over plain HTTP on your own machine.
const secure = process.env.SESSION_COOKIE_SECURE
  ? process.env.SESSION_COOKIE_SECURE === "true"
  : process.env.NODE_ENV === "production";

export async function getToken(): Promise<string | undefined> {
  return (await cookies()).get(COOKIE)?.value;
}

export async function saveToken(token: string, maxAge: number): Promise<void> {
  (await cookies()).set(COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure,
    path: "/",
    maxAge,
  });
}

export async function clearToken(): Promise<void> {
  (await cookies()).delete(COOKIE);
}
