// Which capability (SRS §12.1, mirrored in lib/roles ACTIONS) each page needs.
// The root route guard checks it on every navigation, including a URL typed
// straight into the address bar (REQ-AUTH-008/010); the sidebar uses the same
// map so it only lists pages the role can open. The backend still enforces
// every API call independently.
import { hasCap, type Action, type Role } from "@/lib/roles";

export const extendedModulesEnabled = import.meta.env.VITE_FEATURE_EXTENDED === "true";
const deferred = new Set(["ai", "inclusion", "governance", "mapping", "pipelines"]);

// Router locations contain a pathname, while API links can include search and hash.
function moduleName(pathname: string) {
  const segment = pathname.split(/[?#]/, 1)[0].split("/").find(Boolean) ?? "";
  try {
    return decodeURIComponent(segment).toLowerCase();
  } catch {
    return segment.toLowerCase();
  }
}

export function isRouteEnabled(pathname: string) {
  return extendedModulesEnabled || !deferred.has(moduleName(pathname));
}

export function canOpenRoute(role: Role, link: string) {
  return !!link && isRouteEnabled(link) && hasCap(role, requiredCap(link));
}

/** Pages reachable without signing in. */
export const PUBLIC_PATHS = ["/login", "/reset-password", "/accept-invite"];

// Match a complete top-level segment; anything unlisted only needs a signed-in user.
const ROUTE_CAPS: [string, Action][] = [
  ["/integrations", "integrations.view"],
  ["/onboarding", "integrations.manage"],
  ["/mapping", "mapping.view"],
  ["/pipelines", "pipelines.view"],
  ["/participant-360", "participant360.view"],
  ["/participant", "participant360.view"],
  ["/governance", "governance.view"],
  ["/compliance", "compliance.view"],
  ["/ai", "ai.view"],
  ["/inclusion", "inclusion.view"],
  ["/reports", "reports.view"],
  ["/users", "users.manage"],
  ["/settings", "settings.view"],
  ["/audit", "audit.view"],
  ["/notifications", "notifications.view"],
];

export const isPublicPath = (pathname: string) =>
  PUBLIC_PATHS.some((p) => pathname === p || pathname.startsWith(`${p}/`));

export function requiredCap(pathname: string): Action {
  const path = "/" + moduleName(pathname);
  return ROUTE_CAPS.find(([prefix]) => path === prefix)?.[1] ?? "dashboard.view";
}
