import type { User } from './types'

/** Unknown/pending modes retain the conservative operator workflow. */
export function usesOperatorWorkflow(mode: User['installation_mode']): boolean {
  return mode !== 'private'
}
