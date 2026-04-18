import { useState } from 'react'
import { fmt } from '../App'

export default function SectionCard({ section, meta, onValueChange }) {
  const [search, setSearch] = useState('')

  if (!section) return null

  const years = getYears(section.items)
  const filtered = section.items.filter((item) => {
    const q = search.toLowerCase()
    return (
      item.ref.toLowerCase().includes(q) ||
      item.label.toLowerCase().includes(q)
    )
  })

  function handleInput(ref, year, rawValue) {
    if (!onValueChange) return
    const parsed = rawValue === '' || rawValue === '-' ? null : parseFloat(rawValue.replace(/\s/g, '').replace(',', '.'))
    onValueChange(ref, year, isNaN(parsed) ? null : parsed)
  }

  return (
    <div className="section-card" style={{ '--section-color': meta.color, '--section-bg': meta.bg }}>
      {/* En-tête section */}
      <div className="section-header">
        <div className="section-title">
          <span className="section-icon">{meta.icon}</span>
          <h2>{meta.label}</h2>
          <span className="section-count">{section.items.length} lignes</span>
        </div>
        <input
          className="search-input"
          type="text"
          placeholder="Rechercher ref ou libellé…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {/* Tableau */}
      <div className="table-wrapper">
        <table className="fin-table">
          <thead>
            <tr>
              <th className="col-ref">REF</th>
              <th className="col-label">LIBELLÉ</th>
              {years.map((y) => (
                <th key={y} className="col-year">{y}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={2 + years.length} className="empty-row">
                  Aucun résultat pour « {search} »
                </td>
              </tr>
            ) : (
              filtered.map((item) => {
                const isSynthesis = isSynthesisRow(item.ref, item.label)
                return (
                  <tr key={item.ref} className={isSynthesis ? 'row-synthesis' : ''}>
                    <td className="col-ref">{item.ref}</td>
                    <td className="col-label">{cleanLabel(item.label)}</td>
                    {years.map((y) => {
                      const val = item.values[y]
                      return (
                        <td key={y} className="col-year col-year-input">
                          <input
                            className={`cell-input ${val != null && val < 0 ? 'num-negative' : ''} ${item._modified?.[y] ? 'cell-modified' : ''}`}
                            type="text"
                            defaultValue={val != null ? String(val) : ''}
                            placeholder="—"
                            onChange={(e) => handleInput(item.ref, y, e.target.value)}
                          />
                        </td>
                      )
                    })}
                  </tr>
                )
              })
            )}
          </tbody>

          {/* Ligne totaux */}
          {section.total && (
            <tfoot>
              <tr className="row-total">
                <td colSpan={2}>{meta.totalsLabel}</td>
                {years.map((y) => (
                  <td key={y} className="col-year">
                    {section.total[y] != null ? fmt(section.total[y]) : '—'}
                  </td>
                ))}
              </tr>
            </tfoot>
          )}
        </table>
      </div>
    </div>
  )
}

/* ── Helpers ── */

function getYears(items) {
  const set = new Set()
  items.forEach((item) => Object.keys(item.values).forEach((y) => set.add(y)))
  return [...set].sort()
}

// Lignes de synthèse OHADA
const SYNTHESIS_REFS = new Set([
  'AZ', 'BK', 'BT', 'BZ',
  'CP', 'DD', 'DF', 'DP', 'DT', 'DZ',
  'XA', 'XB', 'XC', 'XD', 'XE',
  'XF', 'XG', 'XH', 'XI',
])

function isSynthesisRow(ref, label) {
  if (SYNTHESIS_REFS.has(ref)) return true
  const upper = label.toUpperCase()
  return (
    upper.includes('TOTAL') ||
    upper.includes('EXCEDENT') ||
    upper.includes('RESULTAT') ||
    upper.includes('MARGE') ||
    upper.includes('VALEUR AJOUTEE') ||
    upper.includes('CHIFFRE')
  )
}

function cleanLabel(label) {
  return label.replace(/\s+\d+(\s+\d+)*$/, '').trim()
}
