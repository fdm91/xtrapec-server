import { useI18n } from '../lib/i18n'

type Props = { total: number; offset: number; pageSize: number; onChange: (offset: number) => void; onPageSizeChange?: (size:number)=>void }
export function Pagination({ total, offset, pageSize, onChange, onPageSizeChange }: Props) {
  const tr = useI18n()
  const pages = Math.max(1, Math.ceil(total / pageSize))
  const current = Math.min(pages, Math.floor(offset / pageSize) + 1)
  const visible = [...new Set([1, pages, current - 1, current, current + 1].filter(n => n >= 1 && n <= pages))].sort((a, b) => a - b)
  const select = (page: number) => onChange((page - 1) * pageSize)
  return <nav className="pagination" aria-label={tr('Paginazione')}>
    {onPageSizeChange && <label className="pagination-size">{tr('Elementi per pagina')} <select value={pageSize} onChange={e=>{onChange(0);onPageSizeChange(Number(e.target.value))}}>{[20,50,100,250].map(n=><option value={n} key={n}>{n}</option>)}</select></label>}
    <span className="pagination-summary">{total ? offset + 1 : 0}–{Math.min(offset + pageSize, total)} {tr('di')} {total}</span>
    <div className="pagination-pages">
      <button type="button" disabled={current === 1} onClick={() => select(1)} aria-label={tr('Prima pagina')}>«</button>
      <button type="button" disabled={current === 1} onClick={() => select(current - 1)} aria-label={tr('Pagina precedente')}>‹</button>
      {visible.map((page, index) => <span className="pagination-slot" key={page}>
        {index > 0 && page - visible[index - 1] > 1 && <span className="pagination-ellipsis" aria-hidden="true">…</span>}
        <button type="button" className={page === current ? 'current' : ''} aria-current={page === current ? 'page' : undefined} onClick={() => select(page)}>{page}</button>
      </span>)}
      <button type="button" disabled={current === pages} onClick={() => select(current + 1)} aria-label={tr('Pagina successiva')}>›</button>
      <button type="button" disabled={current === pages} onClick={() => select(pages)} aria-label={tr('Ultima pagina')}>»</button>
    </div>
  </nav>
}
