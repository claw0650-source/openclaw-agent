/**
 * ROUTER_SECRET Bearer validation.
 * Must be called as the FIRST thing in fetch() before any await.
 */

export function validateAuth(request: Request, routerSecret: string): Response | null {
  const authHeader = request.headers.get("Authorization");
  if (!authHeader || !authHeader.startsWith("Bearer ")) {
    return new Response(JSON.stringify({ error: "Unauthorized" }), {
      status: 401,
      headers: {
        "Content-Type": "application/json",
        "X-Provider": "auth-gate",
        "X-Model-Used": "none",
      },
    });
  }
  const token = authHeader.slice("Bearer ".length).trim();
  if (token !== routerSecret) {
    return new Response(JSON.stringify({ error: "Unauthorized" }), {
      status: 401,
      headers: {
        "Content-Type": "application/json",
        "X-Provider": "auth-gate",
        "X-Model-Used": "none",
      },
    });
  }
  return null; // auth passed
}
