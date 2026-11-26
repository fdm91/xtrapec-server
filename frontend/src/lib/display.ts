import type { CSSProperties } from 'react'

/** Display helpers are deliberately presentation-only: original EML stays intact. */
export function displaySubject(value: string | null | undefined): string {
  return (value || '').replace(/^\s*(?:(?:POSTA\s+CERTIFICATA|CERTIFIED\s+MAIL)\s*:\s*)+/i, '').trim()
}

/** PEC envelopes often contain `"actual@sender" <posta-certificata@provider>`.
 * The transport provider is not the sender. Never change source headers/EML. */
export function displaySender(value: string | null | undefined): string {
  const raw = (value || '').trim().replace(/^['"]?\s*Per\s+conto\s+di\s*:\s*/i, '')
  const transport = raw.match(/^['"]?(.+?)['"]?\s*<posta-certificata@[^<>]+>\s*$/i)
  if (transport) return transport[1].trim().replace(/['"]+$/,'').trim()
  const normal = raw.match(/^['"]?([^<>]+?)['"]?\s*<([^<>]+)>\s*$/)
  if (normal) {
    const name = normal[1].trim().replace(/['"]+$/,'').trim()
    return name ? `${name} <${normal[2]}>` : normal[2]
  }
  return raw.replace(/^['"]+|['"]+$/g,'').trim()
}

export function senderEmail(value: string | null | undefined): string {
  const cleaned = displaySender(value)
  const explicit = cleaned.match(/<([^<>\s]+@[^<>\s]+)>/)
  if (explicit) return explicit[1].toLowerCase()
  const address = cleaned.match(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i)
  return address ? address[0].toLowerCase() : ''
}

export function contactSender(value: string | null | undefined, names: Record<string,string>): string {
  const email = senderEmail(value)
  return (email && names[email]) || displaySender(value)
}


/** Normalize lightweight conversation subjects, including common reply/forward wrappers. */
export function conversationSubject(value: string | null | undefined): string {
  let subject = displaySubject(value)
  for (let i = 0; i < 8; i++) {
    const next = subject.replace(/^\s*(?:Re|Rif|Fw|Fwd|I)\s*:\s*/i, '').trim()
    if (next === subject) break
    subject = next
  }
  return subject
}

/** WCAG 2.2 relative luminance; automatically choose a readable foreground. */
export function labelContrast(hex: string): '#ffffff' | '#000000' {
  if (!/^#[0-9a-f]{6}$/i.test(hex)) return '#000000'
  const channels = [1, 3, 5].map(i => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255
    return c <= .04045 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4)
  })
  const luminance = channels[0] * .2126 + channels[1] * .7152 + channels[2] * .0722
  const contrastWhite = 1.05 / (luminance + .05)
  const contrastDark = (luminance + .05) / .05
  return contrastWhite >= contrastDark ? '#ffffff' : '#000000'
}

export function labelStyle(hex: string): CSSProperties {
  const backgroundColor = /^#[0-9a-f]{6}$/i.test(hex) ? hex : '#dce4f4'
  return { backgroundColor, color: labelContrast(backgroundColor), borderColor: 'transparent' }
}

export function contactRecipients(values: string[], names: Record<string,string>): string {
  return values.map(value => contactSender(value,names)).join(', ')
}
