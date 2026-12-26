export type SearchParams = Record<string, string | string[] | undefined>;

/** One value from the address bar, or an empty string. */
export function param(params: SearchParams, name: string): string {
  const value = params[name];
  return ((Array.isArray(value) ? value[0] : value) ?? "").trim();
}

/** The value, if it is one of those allowed. Anything typed into the address bar is ignored. */
export function choice(params: SearchParams, name: string, allowed: string[]): string {
  const value = param(params, name);
  return allowed.includes(value) ? value : "";
}

export function pageNumber(params: SearchParams): number {
  const page = Number.parseInt(param(params, "page"), 10);
  return page > 0 && page < 100_000 ? page : 1;
}

export function dateParam(params: SearchParams, name: string): string {
  const value = param(params, name);
  return /^\d{4}-\d{2}-\d{2}$/.test(value) && !Number.isNaN(Date.parse(value)) ? value : "";
}
