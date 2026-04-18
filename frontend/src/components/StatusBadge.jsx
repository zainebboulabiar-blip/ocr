export default function StatusBadge({ status, message, filename }) {
  if (status === 'loading') {
    return (
      <div className="status-banner status-loading">
        <span className="spinner" />
        <span>Analyse de <strong>{filename}</strong> en cours…</span>
      </div>
    )
  }

  if (status === 'success') {
    return (
      <div className="status-banner status-success">
        <span>✅</span>
        <span>Extraction réussie — <strong>{filename}</strong></span>
      </div>
    )
  }

  if (status === 'error') {
    return (
      <div className="status-banner status-error">
        <span>❌</span>
        <div>
          <strong>Erreur d'extraction</strong>
          {message && <p className="error-detail">{message}</p>}
        </div>
      </div>
    )
  }

  return null
}