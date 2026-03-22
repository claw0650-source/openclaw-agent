/**
 * Smart model selection.
 * X-Force-Model header overrides all logic.
 * Selection based on context length + tool/code detection.
 */

export interface SelectionInput {
  messages?: Array<{ role: string; content: string | unknown }>;
  tools?: Array<{ type: string; function?: { name: string } }>;
  prompt?: string;
  forceModel?: string | null;
}

const CODE_PATTERN = /def |function |class |import /;
const CODE_TOOL_PATTERN = /^(exec|write|bash|fim)$/;

function totalChars(input: SelectionInput): number {
  let chars = 0;
  if (input.messages) {
    for (const m of input.messages) {
      if (typeof m.content === "string") chars += m.content.length;
    }
  }
  if (input.prompt) chars += input.prompt.length;
  return chars;
}

function hasCodeTools(input: SelectionInput): boolean {
  if (!input.tools) return false;
  return input.tools.some(
    (t) => t.function && CODE_TOOL_PATTERN.test(t.function.name)
  );
}

function hasAnyTools(input: SelectionInput): boolean {
  return !!(input.tools && input.tools.length > 0);
}

function lastMessageHasCode(input: SelectionInput): boolean {
  if (!input.messages || input.messages.length === 0) return false;
  const last = input.messages[input.messages.length - 1];
  if (typeof last.content === "string") return CODE_PATTERN.test(last.content);
  return false;
}

/**
 * Returns the model name to inject into the request before forwarding.
 * Never called for Codestral bypass path Ã¢ that's handled in codestral.ts.
 */
export function selectModel(input: SelectionInput): string {
  // X-Force-Model overrides everything
  if (input.forceModel) return input.forceModel;

  const chars = totalChars(input);

  // Large context Ã¢ mistral-large2
  if (chars > 60000) return "mistral-large2";

  // Code tools present (exec/write/bash/fim) Ã¢ codestral-latest
  // (this case should have been caught by the bypass, but handle defensively)
  if (hasCodeTools(input)) return "codestral-latest";

  // Any tool OR code in last message Ã¢ llama3.3-70b
  if (hasAnyTools(input) || lastMessageHasCode(input)) return "llama3.3-70b";

  // Short context Ã¢ mistral-7b
  if (chars < 4000) return "mistral-7b";

  // Default
  return "llama3.1-8b";
}
