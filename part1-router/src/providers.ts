/**
 * Provider definitions and priority chain.
 * All URL/key values come from CF secrets injected via Env Ã¢ never hardcoded.
 */

export interface Env {
  // Auth
  ROUTER_SECRET: string;

  // KV namespace
  COOLDOWNS: KVNamespace;

  // Snowflake (Tier 1)
  SF_ACCOUNT: string;
  SF_PAT: string;

  // Fireworks (Tier 2a) Ã¢ 5 keys round-robin
  FW_KEY_1: string;
  FW_KEY_2: string;
  FW_KEY_3: string;
  FW_KEY_4: string;
  FW_KEY_5: string;

  // DigitalOcean Gradient (Tier 2b)
  DO_KEY: string;

  // Lightning AI (Tier 2c) Ã¢ 8 keys round-robin
  LIGHTNING_KEY_1: string;
  LIGHTNING_KEY_2: string;
  LIGHTNING_KEY_3: string;
  LIGHTNING_KEY_4: string;
  LIGHTNING_KEY_5: string;
  LIGHTNING_KEY_6: string;
  LIGHTNING_KEY_7: string;
  LIGHTNING_KEY_8: string;

  // Codestral bypass Ã¢ 3 keys round-robin
  CODESTRAL_KEY_1: string;
  CODESTRAL_KEY_2: string;
  CODESTRAL_KEY_3: string;

  // HF llm-worker (floor) Ã¢ URL from secrets, not hardcoded
  LLM_WORKER_URL: string;
  WORKER_SECRET: string;
}

export interface Provider {
  name: string;
  baseUrl: string;
  getApiKey: (env: Env, kv: KVNamespace) => Promise<{ key: string; keyId: string } | null>;
  /** Transform the path e.g. Snowflake has different path structure */
  pathOverride?: string;
}

/** Round-robin index stored in-memory (resets per Worker invocation Ã¢ acceptable for CF Workers) */
let fwIndex = 0;
let lightningIndex = 0;
let codestralIndex = 0;

export function getProviders(env: Env): Provider[] {
  return [
    // Tier 1 Ã¢ Snowflake Cortex
    {
      name: "snowflake",
      baseUrl: `https://${env.SF_ACCOUNT}.snowflakecomputing.com/api/v2/cortex/v1`,
      getApiKey: async () => ({ key: env.SF_PAT, keyId: "sf_pat" }),
    },
    // Tier 2a Ã¢ Fireworks (5 keys round-robin)
    {
      name: "fireworks",
      baseUrl: "https://api.fireworks.ai/inference/v1",
      getApiKey: async (_env, kv) => {
        const keys = [env.FW_KEY_1, env.FW_KEY_2, env.FW_KEY_3, env.FW_KEY_4, env.FW_KEY_5];
        const keyIds = ["fw_key_1", "fw_key_2", "fw_key_3", "fw_key_4", "fw_key_5"];
        // Round-robin, skipping cooled-down keys
        const start = fwIndex;
        for (let i = 0; i < keys.length; i++) {
          const idx = (start + i) % keys.length;
          const { isCoolingDown } = await import("./cooldown");
          if (!(await isCoolingDown(kv, keyIds[idx]))) {
            fwIndex = (idx + 1) % keys.length;
            return { key: keys[idx], keyId: keyIds[idx] };
          }
        }
        return null;
      },
    },
    // Tier 2b Ã¢ DigitalOcean Gradient AI
    {
      name: "digitalocean",
      baseUrl: "https://api.digitalocean.com/v2/gen-ai/llms/chat/completions",
      getApiKey: async () => ({ key: env.DO_KEY, keyId: "do_key" }),
      // DO uses a non-standard path Ã¢ we POST directly to baseUrl
      pathOverride: "",
    },
    // Tier 2c Ã¢ Lightning AI (8 keys round-robin)
    {
      name: "lightning",
      baseUrl: "https://api.lightning.ai",
      getApiKey: async (_env, kv) => {
        const keys = [
          env.LIGHTNING_KEY_1, env.LIGHTNING_KEY_2, env.LIGHTNING_KEY_3, env.LIGHTNING_KEY_4,
          env.LIGHTNING_KEY_5, env.LIGHTNING_KEY_6, env.LIGHTNING_KEY_7, env.LIGHTNING_KEY_8,
        ];
        const keyIds = [
          "lightning_key_1","lightning_key_2","lightning_key_3","lightning_key_4",
          "lightning_key_5","lightning_key_6","lightning_key_7","lightning_key_8",
        ];
        const start = lightningIndex;
        for (let i = 0; i < keys.length; i++) {
          const idx = (start + i) % keys.length;
          const { isCoolingDown } = await import("./cooldown");
          if (!(await isCoolingDown(kv, keyIds[idx]))) {
            lightningIndex = (idx + 1) % keys.length;
            return { key: keys[idx], keyId: keyIds[idx] };
          }
        }
        return null;
      },
    },
    // Floor Ã¢ HF llm-worker (URL from secrets)
    {
      name: "hf-llm-worker",
      baseUrl: `${env.LLM_WORKER_URL}/v1`,
      getApiKey: async () => ({ key: env.WORKER_SECRET, keyId: "worker_secret" }),
    },
  ];
}

/**
 * Get Codestral keys in round-robin. Returns null if all on cooldown.
 */
export async function getCodestralKey(
  env: Env,
  kv: KVNamespace
): Promise<{ key: string; keyId: string } | null> {
  const keys = [env.CODESTRAL_KEY_1, env.CODESTRAL_KEY_2, env.CODESTRAL_KEY_3];
  const keyIds = ["codestral_key_1", "codestral_key_2", "codestral_key_3"];
  const { isCoolingDown } = await import("./cooldown");
  const start = codestralIndex;
  for (let i = 0; i < keys.length; i++) {
    const idx = (start + i) % keys.length;
    if (!(await isCoolingDown(kv, keyIds[idx]))) {
      codestralIndex = (idx + 1) % keys.length;
      return { key: keys[idx], keyId: keyIds[idx] };
    }
  }
  return null;
}
