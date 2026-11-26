/** Outlook-compatible address extraction without silently discarding malformed entries. */
const emailPattern = /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi
const namedPattern = /(?:"[^"\n]*"|[^,;\n<>]*?)\s*<([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})>/gi
export function tokenizeEmails(text: string): string[] {
  const emails: string[] = []
  let rest = text.replace(namedPattern, (_whole, address: string) => { emails.push(address); return ' ' })
  rest = rest.replace(emailPattern, match => { emails.push(match); return ' ' })
  // Preserve malformed tokens so the UI can show validation errors instead of
  // silently dropping a recipient when a clipboard paste contains mixed data.
  const invalid = rest.split(/[,;\s]+/).map(value => value.trim().replace(/^<|>$/g,'')).filter(Boolean)
  return [...emails, ...invalid]
}
