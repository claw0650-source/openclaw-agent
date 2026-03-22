/**
 * CF KV-based provider cooldown.
 * TTL = 65 seconds exactly (integer) â allows full 60s rate-limit window + 5s buffer.
 */

export interface CooldownStore {
  COOLDOWNS: KVNamespace;
}

/**
 * Mark a provider key as cooling down.
 * @param kv    The CF KV namespace bound as COOLDOWNS
 * @param key   Unique identifier for this provider+key combo (e.g. "fw_key_1")
 */
export async function setCooldown(kv: KVNamespace, key: string): Promise<void> {
  await kv.put(`cd:${key}`, "1", { expirationTtl: 65 });
}

/**
 * Check whether a provider key is still cooling down.
 */
export async function isCoolingDown(kv: KVNamespace, key: string): Promise<boolean> {
  const val = await kv.get(`cd:${key}`);
  return val !== null;
}

/**
 * Given an array of keys, return the first one that is not cooling down.
 * Returns null if all keys are on cooldown.
 */
export async function pickAvailableKey(
  kv: KVNamespace,
  keyNames: string[],
  keyValues: string[]
): Promise<{ name: string; value: string } | null> {
  for (let i = 0; i < keyNames.length; i++) {
    const cooling = await isCoolingDown(kv, keyNames[i]);
    if (!cooling) {
      return { name: keyNames[i], value: keyValues[i] };
    }
  }
  return null;
}
