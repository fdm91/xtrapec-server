/** Shared modal keyboard/focus lifecycle. No dependency on a specific page. */
let locks=0
let originalOverflow=''
export function installDialogFocus(dialog: HTMLElement, close: () => void, canClose: () => boolean): () => void {
  const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null
  if(locks++===0)originalOverflow=document.body.style.overflow
  const selector = 'a[href],button,input,select,textarea,iframe,[tabindex],[contenteditable="true"]'
  const candidates = () => Array.from(dialog.querySelectorAll<HTMLElement>(selector)).filter(el =>
    el.tabIndex >= 0 && !el.matches(':disabled,[hidden],input[type="hidden"]') && !el.closest('[inert]') && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden')
  const topmost = () => Array.from(document.querySelectorAll<HTMLElement>('[role="dialog"][aria-modal="true"]')).filter(el => el.getClientRects().length > 0).at(-1) === dialog
  const focusFirst = () => (candidates().find(el => el.hasAttribute('data-ui-autofocus')) || candidates()[0] || dialog).focus({preventScroll:true})
  const onKey = (event: KeyboardEvent) => {
    if (!topmost()) return
    if (event.key === 'Escape') {
      // Let native controls (e.g. an open select) or an inner widget consume Escape first.
      if (!event.defaultPrevented && canClose()) { event.preventDefault(); close() }
    } else if (event.key === 'Tab') {
      const items = candidates(), first = items[0], last = items.at(-1)
      const active = document.activeElement
      if (!first || !last) { event.preventDefault(); dialog.focus(); return }
      if (!dialog.contains(active) || active === dialog || (event.shiftKey ? active === first : active === last)) {
        event.preventDefault(); (event.shiftKey ? last : first).focus()
      }
    }
  }
  const onFocus = (event: FocusEvent) => {
    if (topmost() && event.target instanceof Node && !dialog.contains(event.target)) focusFirst()
  }
  document.body.style.overflow = 'hidden'
  if (!dialog.contains(document.activeElement)) focusFirst()
  document.addEventListener('keydown', onKey)
  document.addEventListener('focusin', onFocus)
  return () => {
    document.removeEventListener('keydown', onKey)
    document.removeEventListener('focusin', onFocus)
    if(--locks===0)document.body.style.overflow = originalOverflow
    if (previous?.isConnected && !dialog.contains(previous)) previous.focus({preventScroll:true})
  }
}
