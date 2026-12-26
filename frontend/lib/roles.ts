import { OPTIONS } from "@/lib/format";
import type { UserProfile } from "@/types/api";

/*
 * These only decide what to show. The API checks every request itself, using the same rules
 * in backend/app/core/access.py.
 */

export const isSupervisor = (profile: UserProfile) => profile.role !== "adjuster";
export const isAdmin = (profile: UserProfile) => profile.role === "admin";
export const regionsOf = (profile: UserProfile) =>
  isAdmin(profile) ? OPTIONS.region : profile.regions;
