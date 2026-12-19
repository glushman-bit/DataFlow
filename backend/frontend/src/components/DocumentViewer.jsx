import { useEffect, useRef, useState } from 'react'

import { ZoomIn, ZoomOut, Download, Printer,  X  } from 'lucide-react'



export default function DocumentViewer({
  document,
  tableId,
  onClose,
  onDownload,
}) {
  const containerRef = useRef(null)
  const [pdfDocument, setPdfDocument] = useState(null)
  const [zoom, setZoom] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const extension = document.fileName.split('.').pop().toLowerCase()

    if (extension !== 'pdf') {
      setLoading(false)
      return
    }
  let cancelled = false
  let loadingTask = null

  async function loadPdf() {
    try {
      setLoading(true)
      setError('')
      setPdfDocument(null)

      const pdfjsLib = await import('pdfjs-dist')
      const pdfWorker = await import(
        'pdfjs-dist/build/pdf.worker.min.mjs?url'
      )

      pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorker.default

      if (cancelled) return

      const blob = await onDownload(
        tableId,
        document.recordId,
        document.fieldName,
        document.filePath
      )

      if (cancelled) return

      loadingTask = pdfjsLib.getDocument({
        data: await blob.arrayBuffer(),
      })

      const pdf = await loadingTask.promise

      if (cancelled) return

      setPdfDocument(pdf)
    } catch {
      if (!cancelled) {
        setError('Не удалось открыть PDF-документ.')
      }
    } finally {
      if (!cancelled) {
        setLoading(false)
      }
    }
  }

  loadPdf()

  return () => {
    cancelled = true

    if (loadingTask) {
      loadingTask.destroy()
    }
  }
}, [document, tableId, onDownload])

  useEffect(() => {
    const extension = document.fileName.split('.').pop().toLowerCase()

    if (extension !== 'docx') return

    let cancelled = false

    async function loadDocx() {
      try {
        setLoading(true)
        setError('')
        setPdfDocument(null)

        const blob = await onDownload(
          tableId,
          document.recordId,
          document.fieldName,
          document.filePath
        )

        if (cancelled) return

        const { renderAsync } = await import('docx-preview')

        if (cancelled || !containerRef.current) return

        containerRef.current.innerHTML = ''

        await renderAsync(
          blob,
          containerRef.current,
          containerRef.current,
          {
            className: 'docx-preview',
            inWrapper: true,
          }
        )
      } catch {
        if (!cancelled) {
          setError('Не удалось открыть DOCX-документ.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadDocx()

    return () => {
      cancelled = true

      if (containerRef.current) {
        containerRef.current.innerHTML = ''
      }
    }
  }, [document, tableId, onDownload])

  useEffect(() => {
    if (!pdfDocument || !containerRef.current) return

    let cancelled = false

    async function renderPages() {
      const container = containerRef.current
      container.innerHTML = ''

      for (let pageNumber = 1; pageNumber <= pdfDocument.numPages; pageNumber++) {
        if (cancelled) return

        const page = await pdfDocument.getPage(pageNumber)
        const viewport = page.getViewport({ scale: zoom })

        const canvas = window.document.createElement('canvas')
        const context = canvas.getContext('2d')

        canvas.width = viewport.width
        canvas.height = viewport.height
        canvas.className = 'pdf-page'

        container.appendChild(canvas)

        await page.render({
          canvasContext: context,
          viewport,
        }).promise
      }
    }

    renderPages().catch(() => {
      if (!cancelled) {
        setError('Ошибка отображения страниц PDF.')
      }
    })

    return () => {
      cancelled = true
    }
  }, [pdfDocument, zoom])

  const handlePrint = async () => {
    const blob = await onDownload(
      tableId,
      document.recordId,
      document.fieldName,
      document.filePath
    )

    const url = URL.createObjectURL(blob)
    const printWindow = window.open(url)

    if (printWindow) {
      printWindow.addEventListener('load', () => {
        printWindow.print()
        URL.revokeObjectURL(url)
      })
    }
  }

  return (
    <div className="document-viewer-overlay" onClick={onClose}>
      <div
        className="document-viewer"
        onClick={event => event.stopPropagation()}
      >
        <div className="document-viewer-header">
          <strong>{document.fileName}</strong>

          <div className="document-viewer-controls">
            <button
              type="button"
              onClick={() => setZoom(value => Math.max(0.5, value - 0.1))}
              title="Уменьшить"
            >
              <ZoomOut size={20} />
            </button>

            <span>{Math.round(zoom * 100)}%</span>

            <button
              type="button"
              onClick={() => setZoom(value => Math.min(2, value + 0.1))}
              title="Увеличить"
            >
              <ZoomIn size={20} />
            </button>

            <button
              type="button"
              onClick={() => onDownload(
                tableId,
                document.recordId,
                document.fieldName,
                document.filePath
              ).then(blob => {
                const url = URL.createObjectURL(blob)
                const link = window.document.createElement('a')
                link.href = url
                link.download = document.fileName
                link.click()
                URL.revokeObjectURL(url)
              })}
              title="Скачать"
            >
              <Download size={20} />
            </button>

            <button type="button" onClick={handlePrint} title="Печать">
              <Printer size={20} />
            </button>

            <button
              type="button"
              className="document-viewer-close"
              onClick={onClose}
              title="Закрыть"
            >
              <X size={24} strokeWidth={2} />
            </button>
          </div>
        </div>

        <div className="document-viewer-content">
          {loading && <p>Загрузка документа...</p>}
          {error && <p>{error}</p>}
          <div ref={containerRef} />
        </div>
      </div>
    </div>
  )
}