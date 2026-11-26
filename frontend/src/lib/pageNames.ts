import { translateText, type Locale } from './i18n'

export const pageNames = {
  dashboard: 'Panoramica', inbox: 'In arrivo', outbox: 'Inviate', bulk: 'Invii massivi',
  drafts: 'Bozze', contacts: 'Rubrica', mailboxes: 'Caselle PEC', workflow: 'Regole ed etichette',
  integrations: 'API e token', users: 'Utenti e gruppi', audit: 'Registro audit', settings: 'Preferenze',
  admin: 'Amministrazione', customization: 'Personalizzazione', security: 'Sicurezza',
} as const
export type Page = keyof typeof pageNames
export const pageTitle = (locale: Locale, page: Page) => translateText(locale, pageNames[page])
