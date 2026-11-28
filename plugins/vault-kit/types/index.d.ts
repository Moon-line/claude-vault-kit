export type VaultKitBand = { text: string }

declare module 'claude-code' {
  interface PluginState {
    'vault-kit': { band: VaultKitBand | null }
  }
}
