import { labelStyle } from '../lib/display'

export type LabelSummary = { id: string; name: string; color: string }

export function LabelBadge({ label, onClick, selected = false }: {
  label: LabelSummary; onClick?: () => void; selected?: boolean
}) {
  return onClick ? <button type="button" className="label-chip label-chip-action" style={labelStyle(label.color)}
    aria-pressed={selected} onClick={onClick} title={label.name}>
    <span className="label-chip-text">{label.name}</span>{selected && <span aria-hidden="true">✓</span>}
  </button> : <span className="label-chip" title={label.name} style={labelStyle(label.color)}>{label.name}</span>
}
