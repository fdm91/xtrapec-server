/** Native browser WebAuthn, no third-party scripts or remotely hosted assets. */
function decode(input: string): ArrayBuffer {
  const padded = input.replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(padded + '='.repeat((4 - padded.length % 4) % 4))
  return Uint8Array.from(raw, c => c.charCodeAt(0)).buffer as ArrayBuffer
}
function encode(input: BufferSource): string {
  // Respect byteOffset/byteLength when WebAuthn returns a typed-array view.
  const bytes = ArrayBuffer.isView(input)
    ? new Uint8Array(input.buffer, input.byteOffset, input.byteLength)
    : new Uint8Array(input)
  let binary = ''
  bytes.forEach(n => { binary += String.fromCharCode(n) })
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
}
type CredentialDescriptorJSON = Omit<PublicKeyCredentialDescriptor, 'id'> & { id: string }
type CreationOptionsJSON = Omit<PublicKeyCredentialCreationOptions, 'challenge' | 'user' | 'excludeCredentials'> & {
  challenge: string
  user: Omit<PublicKeyCredentialUserEntity, 'id'> & { id: string }
  excludeCredentials?: CredentialDescriptorJSON[]
}
type RequestOptionsJSON = Omit<PublicKeyCredentialRequestOptions, 'challenge' | 'allowCredentials'> & {
  challenge: string
  allowCredentials?: CredentialDescriptorJSON[]
}

export async function registerPasskey(options: Record<string, unknown>): Promise<Record<string, unknown>> {
  if (!window.PublicKeyCredential || !navigator.credentials) throw new Error('Browser non compatibile con passkey')
  const opts = options as unknown as CreationOptionsJSON
  const publicKey = { ...opts, challenge: decode(opts.challenge),
    user: { ...opts.user, id: decode(opts.user.id) },
    excludeCredentials: opts.excludeCredentials?.map(item => ({ ...item, id: decode(item.id) })) } as unknown as PublicKeyCredentialCreationOptions
  const credential = await navigator.credentials.create({ publicKey }) as PublicKeyCredential | null
  if (!credential) throw new Error('Registrazione passkey annullata')
  const response = credential.response as AuthenticatorAttestationResponse
  return { id: credential.id, rawId: encode(credential.rawId), type: credential.type,
    response: { attestationObject: encode(response.attestationObject), clientDataJSON: encode(response.clientDataJSON),
      transports: response.getTransports?.() || [] }, clientExtensionResults: credential.getClientExtensionResults() }
}
export async function authenticatePasskey(options: Record<string, unknown>): Promise<Record<string, unknown>> {
  if (!window.PublicKeyCredential || !navigator.credentials) throw new Error('Browser non compatibile con passkey')
  const opts = options as unknown as RequestOptionsJSON
  const publicKey = { ...opts, challenge: decode(opts.challenge),
    allowCredentials: opts.allowCredentials?.map(item => ({ ...item, id: decode(item.id) })) } as unknown as PublicKeyCredentialRequestOptions
  const credential = await navigator.credentials.get({ publicKey }) as PublicKeyCredential | null
  if (!credential) throw new Error('Autenticazione passkey annullata')
  const response = credential.response as AuthenticatorAssertionResponse
  return { id: credential.id, rawId: encode(credential.rawId), type: credential.type,
    response: { authenticatorData: encode(response.authenticatorData), clientDataJSON: encode(response.clientDataJSON),
      signature: encode(response.signature), userHandle: response.userHandle ? encode(response.userHandle) : null },
    clientExtensionResults: credential.getClientExtensionResults() }
}
