"use server";

import { revalidatePath } from "next/cache";
import { api, apiRequest } from "@/lib/api";
import { type FormState, json, textValues, toMessage } from "@/lib/form-state";
import { saveToken } from "@/lib/session";
import type { ImportReport, NewPassword, Token, UserDetail } from "@/types/api";

export interface PasswordState extends FormState {
  /** A temporary password. It is shown once and stored nowhere. */
  password?: string;
}

export interface ImportState extends FormState {
  report?: ImportReport;
}

export async function signIn(previous: FormState, form: FormData): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const { email = "", password = "" } = textValues(form);
  try {
    const response = await apiRequest("/auth/login", {
      method: "POST",
      body: new URLSearchParams({ username: email, password }),
    });
    const body = await response.json();
    if (!response.ok) {
      const error = typeof body.detail === "string" ? body.detail : "Enter your email and password.";
      return { error, values: { email }, attempt };
    }
    await saveToken(body.access_token, body.expires_in);
  } catch (error) {
    return { error: toMessage(error), values: { email }, attempt };
  }
  // The form then opens the app with a full page load. See the sign-out route for why.
  return { success: "Signed in.", attempt };
}

export async function changePassword(previous: FormState, form: FormData): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const { current_password = "", new_password = "", repeated = "" } = textValues(form);
  if (new_password !== repeated) return { error: "The new passwords do not match.", attempt };
  try {
    const token = await api<Token>(
      "/auth/password",
      json("POST", { current_password, new_password }),
    );
    await saveToken(token.access_token, token.expires_in);
  } catch (error) {
    return { error: toMessage(error), attempt };
  }
  revalidatePath("/", "layout");
  return { success: "Your password was changed. Other devices were signed out.", attempt };
}

function toUser(form: FormData) {
  const { email = "", full_name = "", role = "", is_active } = textValues(form);
  const regions = form.getAll("regions").map(String);
  const values = { email, full_name, role, regions: regions.join(","), is_active: is_active ?? "" };
  return { values, user: { email, full_name, role, regions, is_active: is_active !== "off" } };
}

export async function createUser(previous: PasswordState, form: FormData): Promise<PasswordState> {
  const attempt = previous.attempt + 1;
  const { values, user } = toUser(form);
  try {
    const created = await api<NewPassword>("/users", json("POST", user));
    revalidatePath("/users");
    return {
      success: `Created the account for ${created.user.email}.`,
      password: created.temporary_password,
      attempt,
    };
  } catch (error) {
    return { error: toMessage(error), values, attempt };
  }
}

export async function editUser(
  email: string,
  previous: FormState,
  form: FormData,
): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const { values, user } = toUser(form);
  try {
    await api<UserDetail>(`/users/${encodeURIComponent(email)}`, json("PUT", user));
  } catch (error) {
    return { error: toMessage(error), values, attempt };
  }
  revalidatePath("/users", "layout");
  return { success: "The account was saved.", values, attempt };
}

export async function resetPassword(
  email: string,
  previous: PasswordState,
  _form: FormData,
): Promise<PasswordState> {
  void _form;
  const attempt = previous.attempt + 1;
  try {
    const reset = await api<NewPassword>(`/users/${encodeURIComponent(email)}/reset-password`, {
      method: "POST",
    });
    return {
      success: "The old password no longer works, and the person was signed out.",
      password: reset.temporary_password,
      attempt,
    };
  } catch (error) {
    return { error: toMessage(error), attempt };
  }
}

export async function importClaims(previous: ImportState, form: FormData): Promise<ImportState> {
  const attempt = previous.attempt + 1;
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: "Choose a file.", attempt };
  const body = new FormData();
  body.set("file", file);
  body.set("kind", String(form.get("kind")));
  body.set("check_only", String(form.get("intent") !== "import"));
  try {
    const report = await api<ImportReport>("/claims/import", { method: "POST", body });
    if (report.saved) revalidatePath("/", "layout");
    return { report, attempt };
  } catch (error) {
    return { error: toMessage(error), attempt };
  }
}
