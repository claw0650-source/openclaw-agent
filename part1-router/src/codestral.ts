/**
 * Codestral bypass ÃÂ¢ Tier 0.
 * Triggers BEFORE the main provider chain when:
 *   1. Request body contains tools with exec|write|bash|fim function names, OR
 *   2. Body has prompt AND suffix !== undefined (FIM / fill-in-middle request)
 *
 * Routes to https://codestral.mistral.ai/v1 with round-robin across 3 personal keys.
 */

import type { Env } from "./providers";
import { getCodestralKey } from "./providers";
import { setCooldown } from "./cooldown";

const CODESTRAL_BASE_URL = "https://codestral.mistral.ai/v1";
const BYPASS_TOOL_NAMES = new Set(["exec", "write", "bash", "fim"]);

export function shouldBypassToCodestral(body: Record<string, unknown>): boolean {
  // Condition 1: tools include exec/write/bash/fim
  if (Array.isArray(body.tools)) {
    for (const tool of body.tools as Array<{ type: string; function?: { name: string } }>) {
      if (tool.function && BYPASS_TOOL_NAMES.has(tool.function.name)) {
        return true;
      }
    }
  }
  // Condition 2: FIM request (has prompt + suffix field)
  if (typeof body.prompt === "string" && body.suffix !== undefined) {
    return true;
  }
  return false;
}

export async function handleCodestral(
  request: Request,
  path: string,
  body: Record<string, unknown>,
  env: Env
): Promise<Response> {
  const keyInfo = await getCodestralKey(env, env.COOLDOWNS);

  if (!keyInfo) {
    return new Response(JSON.stringify({ error: "All Codestral keys on cooldown" }), {
      status: 429,
      headers: {
        "Content-Type": "application/json",
        "X-Provider": "codestral",
        "X-Model-Used": "codestral-latest",
        "Retry-After": "65",
      },
    });
  }

  // Force model to codestral-latest
  body.model = "codestral-latest";

  const upstreamUrl = `${CODESTRAL_BASE_URL}${path}`;

  const upstreamReq = new Request(upstreamUrl, {
    method: request.method,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${keyInfo.key}`,
    },
    body: JSON.stringify(body),
  });

  let resp: Response;
  try {
    resp = await fetch(upstreamReq);
  } catch (err) {
    return new Response(JSON.stringify({ error: "Codestral upstream unreachable", detail: String(err) }), {
      status: 502,
      headers: {
        "Content-Type": "application/json",
        "X-Provider": "codestral",
        "X-Model-Used": "codestral-latest",
      },
    });
  }

  if (resp.status === 429) {
    await setCooldown(env.COOLDOWNS, keyInfo.keyId);
    // Optionally retry with next key ÃÂ¢ for simplicity, return 429
    return new Response(resp.body, {
      status: 429,
      headers: {
        "Content-Type": "application/json",
        "X-Provider": "codestral",
        "X-Model-Used": "codestral-latest",
        "Retry-After": "65",
      },
    });
  }

  // Pipe response body directly ÃÂ¢ NEVER await resp.json() to preserve streaming
  return new Response(resp.body, {
    status: resp.status,
    headers: {
      "Content-Type": resp.headers.get("Content-Type") ?? "application/json",
      "X-Provider": "codestral",
      "X-Model-Used": "codestral-latest",
    },
  });
}
