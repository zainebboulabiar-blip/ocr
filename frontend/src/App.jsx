import { useState, useEffect } from 'react'
import FileUpload from './components/FileUpload'
import SectionCard from './components/SectionCard'
import StatusBadge from './components/StatusBadge'

const API_BASE = '/api'

const SECTION_META = {
  actif: {
    label: 'ACTIF',
    icon: '📈',
    color: '#2563eb',
    bg: '#eff6ff',
    totalsLabel: 'TOTAL ACTIF',
  },
  passif: {
    label: 'PASSIF',
    icon: '📉',
    color: '#7c3aed',
    bg: '#f5f3ff',
    totalsLabel: 'TOTAL PASSIF',
  },
  compte_resultat: {
    label: 'COMPTE DE RÉSULTAT',
    icon: '💹',
    color: '#059669',
    bg: '#ecfdf5',
    totalsLabel: 'TOTAL PRODUITS',
  },
  flux: {
    label: 'FLUX DE TRÉSORERIE',
    icon: '💰',
    color: '#d97706',
    bg: '#fffbeb',
    totalsLabel: 'TOTAL FLUX',
  },
}

/** Copie profonde d'un objet section pour le rendre mutable */
function cloneSection(section) {
  if (!section) return null
  return {
    ...section,
    items: section.items.map((item) => ({
      ...item,
      values: { ...item.values },
      _modified: {},
    })),
    total: section.total ? { ...section.total } : null,
  }
}

/** Recalcule le total d'une section à partir de ses items */
function recalcTotal(items) {
  const totals = {}
  for (const item of items) {
    for (const [year, val] of Object.entries(item.values)) {
      if (val != null && val > 0) {
        totals[year] = (totals[year] ?? 0) + val
      }
    }
  }
  return Object.keys(totals).length ? totals : null
}

export default function App() {
  const [status, setStatus] = useState('idle') // idle | loading | success | error
  const [result, setResult] = useState(null)
  const [formData, setFormData] = useState(null)  // copie éditable des sections
  const [errorMsg, setErrorMsg] = useState('')
  const [activeSection, setActiveSection] = useState('actif')
  const [apiHealth, setApiHealth] = useState(null)

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((r) => r.json())
      .then((d) => setApiHealth(d.status === 'healthy' ? 'ok' : 'error'))
      .catch(() => setApiHealth('error'))
  }, [])

  async function handleUpload(file) {
    setStatus('loading')
    setResult(null)
    setFormData(null)
    setErrorMsg('')

    const form = new FormData()
    form.append('file', file)

    try {
      const res = await fetch(`${API_BASE}/extract`, {
        method: 'POST',
        body: form,
      })
      const data = await res.json()

      if (!res.ok) {
        throw new Error(data.detail || `Erreur HTTP ${res.status}`)
      }

      setResult(data)
      setStatus(data.success ? 'success' : 'error')
      if (!data.success) {
        setErrorMsg(data.error_details || data.message)
        return
      }

      // Initialiser formData avec des copies mutables de chaque section
      setFormData({
        actif:           cloneSection(data.actif),
        passif:          cloneSection(data.passif),
        compte_resultat: cloneSection(data.compte_resultat),
        flux:            cloneSection(data.flux),
      })

      // Sélectionner la première section non-nulle
      const first = ['actif', 'passif', 'compte_resultat', 'flux'].find((k) => data[k])
      if (first) setActiveSection(first)
    } catch (err) {
      setStatus('error')
      setErrorMsg(err.message)
    }
  }

  /** Appelé par SectionCard quand l'utilisateur modifie une cellule */
  function handleValueChange(sectionKey, ref, year, newValue) {
    setFormData((prev) => {
      if (!prev || !prev[sectionKey]) return prev
      const section = prev[sectionKey]
      const items = section.items.map((item) => {
        if (item.ref !== ref) return item
        const values = { ...item.values, [year]: newValue }
        if (newValue === null) delete values[year]
        return {
          ...item,
          values,
          _modified: { ...(item._modified || {}), [year]: true },
        }
      })
      const total = recalcTotal(items)
      return { ...prev, [sectionKey]: { ...section, items, total } }
    })
  }

  /** Télécharge les données du formulaire en JSON */
  function handleExport() {
    if (!formData) return
    const exportData = {}
    for (const [key, section] of Object.entries(formData)) {
      if (!section) continue
      exportData[key] = {
        statement_type: section.statement_type,
        total: section.total,
        items: section.items.map(({ ref, label, values }) => ({ ref, label, values })),
      }
    }
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `bilan_financier_${new Date().toISOString().slice(0, 10)}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const availableSections = formData
    ? ['actif', 'passif', 'compte_resultat', 'flux'].filter((k) => formData[k])
    : []

  const noSectionsFound = status === 'success' && result && availableSections.length === 0

  return (
    <div className="app">
      {/* ── En-tête ── */}
      <header className="header">
        <div className="header-inner">
          <div className="header-title">
            <span className="header-icon">📊</span>
            <div>
              <h1>Extraction Financière OHADA</h1>
              <p>Déposez un bilan (PDF / image / Excel) pour extraire et remplir automatiquement les champs</p>
            </div>
          </div>
          <div className="api-badge">
            <span className={`dot ${apiHealth === 'ok' ? 'dot-green' : 'dot-red'}`} />
            API {apiHealth === 'ok' ? 'connectée' : 'hors ligne'}
          </div>
        </div>
      </header>

      <main className="main">
        {/* ── Upload ── */}
        <FileUpload onUpload={handleUpload} loading={status === 'loading'} />

        {/* ── Résultat statut ── */}
        {status !== 'idle' && (
          <StatusBadge status={status} message={errorMsg} filename={result?.filename} />
        )}

        {/* ── Formulaire rempli automatiquement ── */}
        {status === 'success' && formData && (
          <>
            {noSectionsFound ? (
              <RawTextDebug rawText={result.raw_text} />
            ) : (
              <>
                {/* Onglets de sections */}
                <div className="summary-cards">
                  {availableSections.map((key) => {
                    const meta = SECTION_META[key]
                    const section = formData[key]
                    const itemCount = section?.items?.length ?? 0
                    const total = section?.total ?? {}
                    const years = Object.keys(total).sort()
                    const lastYear = years[years.length - 1]
                    const lastTotal = lastYear ? total[lastYear] : null

                    return (
                      <button
                        key={key}
                        className={`summary-card ${activeSection === key ? 'active' : ''}`}
                        style={{ '--card-color': meta.color, '--card-bg': meta.bg }}
                        onClick={() => setActiveSection(key)}
                      >
                        <span className="card-icon">{meta.icon}</span>
                        <div className="card-body">
                          <span className="card-label">{meta.label}</span>
                          <span className="card-count">{itemCount} lignes</span>
                          {lastTotal != null && (
                            <span className="card-total">
                              {lastYear} : {fmt(lastTotal)}
                            </span>
                          )}
                        </div>
                      </button>
                    )
                  })}
                </div>

                {/* Barre d'actions */}
                <div className="form-actions">
                  <span className="form-hint">
                    Les champs sont éditables — modifiez les valeurs directement dans le tableau.
                  </span>
                  <button className="export-btn" onClick={handleExport}>
                    Exporter JSON
                  </button>
                </div>

                {/* Tableau de la section active avec champs éditables */}
                {activeSection && formData[activeSection] && (
                  <SectionCard
                    key={activeSection}
                    section={formData[activeSection]}
                    meta={SECTION_META[activeSection]}
                    onValueChange={(ref, year, val) =>
                      handleValueChange(activeSection, ref, year, val)
                    }
                  />
                )}

                {/* Texte OCR brut (debug) */}
                {result?.raw_text && <RawTextDebug rawText={result.raw_text} collapsed />}
              </>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export function fmt(n) {
  if (n == null) return '—'
  return new Intl.NumberFormat('fr-FR', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(n)
}

function RawTextDebug({ rawText, collapsed = false }) {
  const [open, setOpen] = useState(!collapsed)

  if (!rawText) {
    return (
      <div className="debug-panel debug-empty">
        <strong>Aucune donnée extraite.</strong> Le texte OCR est vide ou le document
        ne contient pas de codes REF OHADA reconnus (AD, AI, CA, TA, FI…).
        Vérifiez la qualité du scan et que <code>DEBUG=True</code> est défini dans{' '}
        <code>.env</code> pour voir le texte brut.
      </div>
    )
  }

  return (
    <div className="debug-panel">
      <button className="debug-toggle" onClick={() => setOpen((o) => !o)}>
        <span>{open ? '▼' : '▶'}</span>
        {collapsed ? 'Texte OCR brut (debug)' : 'Texte OCR extrait — aucun indicateur reconnu'}
        <span className="debug-chars">{rawText.length} caractères</span>
      </button>
      {open && <pre className="debug-raw">{rawText}</pre>}
    </div>
  )
}
