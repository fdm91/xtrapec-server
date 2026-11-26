#!/usr/bin/env node
// Browser-API mock regression: JSON base64url credential IDs and BufferSource views.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { existsSync, mkdtempSync, renameSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const tmp = mkdtempSync(path.join(tmpdir(), 'xtrapec-webauthn-'))
try {
  const localTsc = path.join(root, 'frontend/node_modules/.bin/tsc')
  const compiler = existsSync(localTsc) ? localTsc : (process.platform === 'win32' ? 'tsc.cmd' : 'tsc')
  const source = path.join(root, 'frontend/src/lib/webauthn.ts')
  execFileSync(compiler, [
    '--strict', '--target', 'ES2022', '--module', 'ES2022', '--lib', 'DOM,ES2022', '--outDir', tmp, source,
  ], { stdio: 'inherit', env: process.env, ...(process.platform === 'win32' ? {} : { shell: false }) })
  renameSync(path.join(tmp, 'webauthn.js'), path.join(tmp, 'webauthn.mjs'))
  const { registerPasskey, authenticatePasskey } = await import(pathToFileURL(path.join(tmp, 'webauthn.mjs')).href)
  const b64url = input => Buffer.from(input).toString('base64url')
  const rawId = Uint8Array.from([99, 11, 22, 33, 99]).subarray(1, 4)
  let creationOptions, requestOptions
  Object.defineProperty(globalThis, 'window', { configurable: true, value: { PublicKeyCredential: class {} } })
  Object.defineProperty(globalThis, 'navigator', {
    configurable: true,
    value: { credentials: {
      create: async ({ publicKey }) => {
        creationOptions = publicKey
        return { id: 'credential', type: 'public-key', rawId,
          response: { attestationObject: rawId, clientDataJSON: rawId, getTransports: () => ['internal'] },
          getClientExtensionResults: () => ({}) }
      },
      get: async ({ publicKey }) => {
        requestOptions = publicKey
        return { id: 'credential', type: 'public-key', rawId,
          response: { authenticatorData: rawId, signature: rawId, clientDataJSON: rawId, userHandle: rawId },
          getClientExtensionResults: () => ({}) }
      },
    } },
  })
  const registered = await registerPasskey({
    challenge: b64url([1, 2]), user: { id: b64url([3, 4]), name: 'test', displayName: 'test' },
    rp: { name: 'XtraPEC' }, pubKeyCredParams: [{ type: 'public-key', alg: -7 }],
    excludeCredentials: [{ type: 'public-key', id: b64url([5, 6]) }],
  })
  assert.deepEqual([...new Uint8Array(creationOptions.challenge)], [1, 2])
  assert.deepEqual([...new Uint8Array(creationOptions.user.id)], [3, 4])
  assert.deepEqual([...new Uint8Array(creationOptions.excludeCredentials[0].id)], [5, 6])
  assert.equal(registered.rawId, b64url([11, 22, 33]))
  assert.equal(registered.response.attestationObject, b64url([11, 22, 33]))
  const authenticated = await authenticatePasskey({
    challenge: b64url([7, 8]), allowCredentials: [{ type: 'public-key', id: b64url([9, 10]) }],
  })
  assert.deepEqual([...new Uint8Array(requestOptions.challenge)], [7, 8])
  assert.deepEqual([...new Uint8Array(requestOptions.allowCredentials[0].id)], [9, 10])
  assert.equal(authenticated.rawId, b64url([11, 22, 33]))
  assert.equal(authenticated.response.userHandle, b64url([11, 22, 33]))
  console.log('[WebAuthn] PASS: creation, assertion, credential IDs and sliced BufferSource encoding')
} finally {
  rmSync(tmp, { recursive: true, force: true })
}
