/** Only server-sanitized HTML is accepted. Never pass composer source directly. */
export function MailHtmlView({ html, title, preview=false }: {html:string;title:string;preview?:boolean}) {
  const document = `<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'"><meta name="referrer" content="no-referrer"><style>body{font:15px/1.6 Arial,sans-serif;color:#1c2535;background:#fff;padding:22px;margin:0;overflow-wrap:anywhere}table{max-width:100%}img{max-width:100%;height:auto}a{color:#126ac4}</style></head><body>${html}</body></html>`
  return <iframe className="message-html" title={title} referrerPolicy="no-referrer" sandbox={preview?'':'allow-popups allow-popups-to-escape-sandbox'} loading={preview?'eager':'lazy'} srcDoc={document}/>
}
