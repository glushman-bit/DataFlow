import { useEffect, useRef, useState } from 'react'

import { ZoomIn, ZoomOut, Download, Printer,  X  } from 'lucide-react'


async function requiresXlsxNormalization(blob) {
  const JSZip = (await import('jszip')).default
  const zip = await JSZip.loadAsync(blob)

  const workbookFile = zip.file('xl/workbook.xml')

  if (!workbookFile) {
    throw new Error('В XLSX отсутствует xl/workbook.xml')
  }

  const workbookXml = await workbookFile.async('string')

  return /<x:workbook\b/.test(workbookXml)
}

async function normalizeXlsxBlob(blob) {
  const JSZip = (await import('jszip')).default
  const zip = await JSZip.loadAsync(blob)

  const workbookFile = zip.file('xl/workbook.xml')

  if (!workbookFile) {
    throw new Error('В XLSX отсутствует xl/workbook.xml')
  }

  let workbookXml = await workbookFile.async('string')

  const namespace =
    'http://schemas.openxmlformats.org/spreadsheetml/2006/main'

  if (!workbookXml.includes(`xmlns:x="${namespace}"`)) {
    throw new Error('Неожиданная структура пространства имён XLSX')
  }

  workbookXml = workbookXml
    .replace(`xmlns:x="${namespace}"`, `xmlns="${namespace}"`)
    .replace(/(<\/?)x:/g, '$1')

  zip.file('xl/workbook.xml', workbookXml)

  // Нормализация путей связей таблиц Excel
  const worksheetRelsFiles = zip.file(
    /^xl\/worksheets\/_rels\/sheet\d+\.xml\.rels$/
  )

  for (const file of worksheetRelsFiles) {
    let relsXml = await file.async('string')

    relsXml = relsXml.replace(
      /(<Relationship\b(?=[^>]*\bType="[^"]*\/table")[^>]*\bTarget=")\/xl\/tables\/([^"]+\.xml)"/g,
      '$1../tables/$2"'
    )

    zip.file(file.name, relsXml)
  }


  const sheetFile = zip.file('xl/worksheets/sheet1.xml')
  const relsFile = zip.file('xl/worksheets/_rels/sheet1.xml.rels')

  if (sheetFile) {
    const xml = await sheetFile.async('string')
    console.log('Лист после нормализации:', xml.match(/<[^>]*tableParts[\s\S]*?<\/[^>]*tableParts>/)?.[0])
  }

  if (relsFile) {
    console.log('Связи листа после нормализации:', await relsFile.async('string'))
  }


  return zip.generateAsync({
    type: 'arraybuffer',
    compression: 'DEFLATE',
  })
}

async function parseXlsxBlob(blob) {
  const ExcelJS = await import('exceljs')
  const workbook = new ExcelJS.Workbook()

  await workbook.xlsx.load(await blob.arrayBuffer())

  return workbook.worksheets.map(worksheet => {
    const rows = []

    worksheet.eachRow({ includeEmpty: false }, row => {
      const cells = []

      row.eachCell({ includeEmpty: true }, (cell, columnNumber) => {
        const style = {}

        if (cell.value !== null && cell.value !== undefined) {
          if (cell.font?.bold) style.fontWeight = 'bold'
          if (cell.font?.italic) style.fontStyle = 'italic'

          if (cell.font?.color?.argb) {
            style.color = `#${cell.font.color.argb.slice(-6)}`
          }

          if (
            cell.fill?.type === 'pattern' &&
            cell.fill.pattern === 'solid' &&
            cell.fill.fgColor?.argb
          ) {
            style.backgroundColor =
              `#${cell.fill.fgColor.argb.slice(-6)}`
          }

          if (cell.alignment?.horizontal) {
            style.textAlign = cell.alignment.horizontal
          }

          if (cell.alignment?.vertical) {
            style.verticalAlign = cell.alignment.vertical
          }

          if (cell.alignment?.wrapText) {
            style.whiteSpace = 'pre-wrap'
          }
        }

        cells[columnNumber - 1] = {
          text: cell.text || '',
          style,
        }
      })

      rows.push(cells)
    })

    return {
      name: worksheet.name,
      rows,
      columnWidths: Array.from(
        { length: worksheet.columnCount },
        (_, index) => {
          const width = worksheet.getColumn(index + 1).width
          return width ? `${width * 7}px` : '100px'
        }
      ),
    }
  })
}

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
  const [excelSheets, setExcelSheets] = useState([])
  const [activeSheetIndex, setActiveSheetIndex] = useState(0)
  const [normalizationRequired, setNormalizationRequired] = useState(false)
  const [pendingXlsxBlob, setPendingXlsxBlob] = useState(null)

  async function handleNormalizeAndOpen() {
    if (!pendingXlsxBlob) return

    try {
      setLoading(true)
      setError('')

      const normalizedData = await normalizeXlsxBlob(pendingXlsxBlob)

      const normalizedBlob = new Blob([normalizedData], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      })

      const sheets = await parseXlsxBlob(normalizedBlob)

      setExcelSheets(sheets)
      setActiveSheetIndex(0)
      setNormalizationRequired(false)
      setPendingXlsxBlob(null)
      } catch (error) {
        console.error('Ошибка нормализации XLSX:', error)
        console.error('Текст ошибки:', error?.message)
        console.error('Стек ошибки:', error?.stack)

        setError('Не удалось обработать XLSX-документ.')
      setNormalizationRequired(false)
      setPendingXlsxBlob(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const extension = document.fileName.split('.').pop().toLowerCase()

    if (extension !== 'pdf') {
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

    const container = containerRef.current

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

        container.innerHTML = ''

        await renderAsync(
          blob,
          container,
          container,
          {
            className: 'docx-preview',
            inWrapper: true,
          }
        )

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

      if (container) {
        container.innerHTML = ''
      }
    }
  }, [document, tableId, onDownload])

  useEffect(() => {
    const extension = document.fileName.split('.').pop().toLowerCase()

    if (extension !== 'xlsx') return

    let cancelled = false

    async function loadExcel() {
      try {
        setLoading(true)
        setError('')
        setExcelSheets([])
        setActiveSheetIndex(0)
        setPdfDocument(null)

        const blob = await onDownload(
          tableId,
          document.recordId,
          document.fieldName,
          document.filePath
        )

        if (cancelled) return

        const needsNormalization = await requiresXlsxNormalization(blob)

        if (cancelled) return

        if (needsNormalization) {
          setPendingXlsxBlob(blob)
          setNormalizationRequired(true)
          return
        }

        const sheets = await parseXlsxBlob(blob)

        if (!cancelled) {
          setExcelSheets(sheets)
        }
      } catch (error) {
        console.error('Ошибка открытия XLSX:', error)

        if (!cancelled) {
          setError('Не удалось открыть XLSX-документ.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadExcel()

    return () => {
      cancelled = true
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

      {normalizationRequired && (
        <div className="normalization-modal-overlay">
          <div
            className="normalization-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="normalization-modal-title"
            onClick={event => event.stopPropagation()}
          >
            <h3 id="normalization-modal-title">
              Особенности открытия документа
            </h3>

            <p>
              Для просмотра этого Excel-файла необходима дополнительная
              техническая обработка. DataFlow создаст временную копию
              документа для обеспечения совместимости с просмотрщиком.
            </p>

            <p>
              Исходный файл не изменяется и останется доступен для скачивания.
            </p>

            <div className="normalization-modal-actions">
              <button
                type="button"
                onClick={handleNormalizeAndOpen}
              >
                Открыть с обработкой
              </button>

              <button
                type="button"
                onClick={() => {
                  setNormalizationRequired(false)
                  setPendingXlsxBlob(null)
                  setError(
                    'Документ не открыт. Вы можете скачать оригинальный файл.'
                  )
                }}
              >
                Не изменять документ
              </button>
            </div>
          </div>
        </div>
      )}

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
          {excelSheets.length > 0 ? (
            <div className="excel-viewer">
              <div className="excel-sheet-tabs">
                  {excelSheets.map((sheet, index) => (
                    <button
                      key={sheet.name}
                      type="button"
                      className={index === activeSheetIndex ? 'active' : ''}
                      onClick={() => setActiveSheetIndex(index)}
                    >
                      {sheet.name}
                    </button>
                  ))}
                </div>

                <div
                  className="excel-table-container">
                {(() => {
                  const sheet = excelSheets[activeSheetIndex]

                  return (
                    <table className="excel-table">
                      <colgroup>
                        {sheet.columnWidths.map((width, index) => (
                          <col key={index} style={{ width }} />
                        ))}
                      </colgroup>

                      <tbody>
                        {sheet.rows.map((row, rowIndex) => (
                          <tr key={rowIndex}>
                            {row.map((cell, cellIndex) => (
                              <td key={cellIndex} style={cell.style}>
                                {cell.text}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )
                })()}
              </div>
            </div>
          ) : (
            <div ref={containerRef} />
          )}
        </div>
      </div>
    </div>
  )
}
