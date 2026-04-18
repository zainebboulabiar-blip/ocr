import { useRef, useState } from 'react'

const ACCEPTED = '.pdf,.jpg,.jpeg,.png,.tiff,.bmp,.xlsx,.xls'

export default function FileUpload({ onUpload, loading }) {
  const inputRef = useRef()
  const [dragging, setDragging] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)

  function handleFile(file) {
    if (!file) return
    setSelectedFile(file)
  }

  function handleDrop(e) {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    handleFile(file)
  }

  function handleChange(e) {
    handleFile(e.target.files[0])
  }

  function handleSubmit(e) {
    e.preventDefault()
    if (selectedFile) onUpload(selectedFile)
  }

  return (
    <form className="upload-form" onSubmit={handleSubmit}>
      <div
        className={`dropzone ${dragging ? 'dragging' : ''} ${selectedFile ? 'has-file' : ''}`}
        onClick={() => inputRef.current.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED}
          style={{ display: 'none' }}
          onChange={handleChange}
        />

        {selectedFile ? (
          <div className="file-preview">
            <span className="file-icon">{fileIcon(selectedFile.name)}</span>
            <div className="file-info">
              <span className="file-name">{selectedFile.name}</span>
              <span className="file-size">{fileSize(selectedFile.size)}</span>
            </div>
            <button
              type="button"
              className="remove-btn"
              onClick={(e) => { e.stopPropagation(); setSelectedFile(null) }}
            >
              ✕
            </button>
          </div>
        ) : (
          <div className="dropzone-hint">
            <span className="upload-icon">📂</span>
            <p className="hint-main">Glissez-déposez votre bilan ici</p>
            <p className="hint-sub">ou cliquez pour sélectionner un fichier</p>
            <p className="hint-formats">PDF · JPG · PNG · TIFF · BMP · XLSX · XLS — max 50 MB</p>
          </div>
        )}
      </div>

      <button
        type="submit"
        className="submit-btn"
        disabled={!selectedFile || loading}
      >
        {loading ? (
          <>
            <span className="spinner" />
            Extraction en cours…
          </>
        ) : (
          'Extraire les données financières'
        )}
      </button>
    </form>
  )
}

function fileIcon(name) {
  const ext = name.split('.').pop().toLowerCase()
  if (ext === 'pdf') return '📄'
  if (['jpg', 'jpeg', 'png', 'bmp', 'tiff'].includes(ext)) return '🖼️'
  if (['xlsx', 'xls'].includes(ext)) return '📊'
  return '📎'
}

function fileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}