export const DEFAULT_BASE_URL: string;

export interface QuantGapProviderOptions {
  apiKey?: string;
  baseUrl?: string;
  paymentSigner?: (challenge402: Record<string, unknown>, walletProvider?: unknown) => Promise<string> | string;
  fetchImpl?: typeof fetch;
}

export interface QuantGapVerifyResult {
  verified: boolean;
  algorithm: string;
  sourceField?: string;
  computedSha256: string | null;
  expectedSha256: string | null;
}

export interface AgentKitAction {
  name: string;
  description: string;
  schema: Record<string, unknown>;
  invoke: (args?: Record<string, unknown>) => Promise<string>;
}

export interface QuantGapActionProvider {
  name: string;
  supportsNetwork: (network: unknown) => boolean;
  getActions: (walletProvider?: unknown) => AgentKitAction[];
}

export function canonicalSha256(obj: unknown): string;
export function verifyQuantGapPayload(payload: Record<string, unknown>, expectedSha256?: string | null): QuantGapVerifyResult;
export function quantgapActionProvider(options?: QuantGapProviderOptions): QuantGapActionProvider;
