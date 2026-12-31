// Shared by the k6 script and the Node runner.
export const USERS = 100;
export const LIMIT_MS = 2000;

/** Requests sent together when a user opens each page. */
export const PAGES = [
  { name: "dashboard", paths: ["/dashboard", "/notifications/history?limit=50"] },
  { name: "register", paths: ["/compliance/requirements", "/compliance/calendar"] },
  { name: "documents", paths: ["/compliance/documents"] },
  { name: "review queue", paths: ["/compliance/review-queue"] },
  { name: "reports", paths: ["/reports/types", "/reports"] },
];

/** Seconds spent reading a page. */
export const thinkTime = () => 3 + Math.random() * 4;
