import { useState, useEffect, useCallback } from "react";
import { ZoomIn, ZoomOut, Download, Printer } from 'lucide-react'
import {
  getFields,
  deleteField,
  reorderFields,
  getRecords,
  getOverdueRecords,
  createRecord,
  updateRecord,
  deleteRecord,
  downloadRecordImage,
  downloadRecordFile,
} from '../api/tables'
import DocumentViewer from './DocumentViewer'
import { X } from 'lucide-react'


function getCurrentDateTime(fieldType) {
    const now = new Date()

    if (fieldType === 'date') {
      const year = now.getFullYear()
      const month = String(now.getMonth() + 1).padStart(2, '0')
      const day = String(now.getDate()).padStart(2, '0')

      return `${year}-${month}-${day}`
    }

    if (fieldType === 'datetime') {
      const year = now.getFullYear()
      const month = String(now.getMonth() + 1).padStart(2, '0')
      const day = String(now.getDate()).padStart(2, '0')
      const hours = String(now.getHours()).padStart(2, '0')
      const minutes = String(now.getMinutes()).padStart(2, '0')

      return `${year}-${month}-${day}T${hours}:${minutes}`
    }

    return ''
  }

function formatDateTime(value) {
    if (!value) return ''

    const date = new Date(value)

    if (Number.isNaN(date.getTime())) {
      return value
    }

    return date.toLocaleString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

function getInitialRecordValues(fields) {
  const values = {}

  fields.forEach(field => {
    if (
      field.settings?.auto_now &&
      (field.field_type === 'date' || field.field_type === 'datetime')
    ) {
      values[field.name] = getCurrentDateTime(field.field_type)
    }
  })

  return values
}

function TableDetail({ table }) {
  const [fields, setFields] = useState([])
  const [draggedFieldId, setDraggedFieldId] = useState(null)
  const [dragOverFieldId, setDragOverFieldId] = useState(null)
  const [records, setRecords] = useState([])
  const [overdueRecords, setOverdueRecords] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [isAddingRecord, setIsAddingRecord] = useState(false)
  const [isUpdatingRecord, setIsUpdatingRecord] = useState(false)
  const [isDeletingField, setIsDeletingField] = useState(false)
  const [newRecordValues, setNewRecordValues] = useState({})
  const [recordToDelete, setRecordToDelete] = useState(null)
  const [fieldToDelete, setFieldToDelete] = useState(null)
  const [isDeletingRecord, setIsDeletingRecord] = useState(false)
  const [editingRecordId, setEditingRecordId] = useState(null)
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [fieldErrors, setFieldErrors] = useState({})
  const [editFieldErrors, setEditFieldErrors] = useState({})
  const [editError, setEditError] = useState('')
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [isOverdueModalOpen, setIsOverdueModalOpen] = useState(false)
  const [imageFiles, setImageFiles] = useState({})
  const [fileFiles, setFileFiles] = useState({})
  const [selectedImage, setSelectedImage] = useState(null)
  const [selectedDocument, setSelectedDocument] = useState(null)
  const [zoomLevel, setZoomLevel] = useState(1)
  const handleDownloadDocument = useCallback(
    (tableId, recordId, fieldName, filePath) => {
      return downloadRecordFile(tableId, recordId, fieldName, filePath)
    },
    []
  )
  const [hasMoreRecords, setHasMoreRecords] = useState(true)
  const [isLoadingMore, setIsLoadingMore] = useState(false)
  const [recordsOffset, setRecordsOffset] = useState(0)

  const [loadMoreError, setLoadMoreError] = useState('')

  function closeImageViewer() {
    setSelectedImage(null)
    setZoomLevel(1)
  }

  function zoomIn() {
    setZoomLevel((prev) => Math.min(prev + 0.25, 3))
  }

  function zoomOut() {
    setZoomLevel((prev) => Math.max(prev - 0.25, 0.25))
  }

  async function handleSaveImage() {
  try {
    const blob = await downloadRecordImage(
      table.id,
      selectedImage.recordId,
      selectedImage.fieldName,
      selectedImage.imagePath
    )

    const objectUrl = URL.createObjectURL(blob)
    const link = document.createElement('a')

    link.href = objectUrl
    link.download = selectedImage.imagePath.split('/').pop() || 'image.jpg'

    document.body.appendChild(link)
    link.click()
    link.remove()

    URL.revokeObjectURL(objectUrl)
  } catch (error) {
    setError(error.message)
  }
}

  function handlePrintImage() {
    const printWindow = window.open('', '_blank')

    if (!printWindow) {
      setError('Разрешите открытие всплывающих окон для печати.')
      return
    }

    printWindow.document.write(`
      <!DOCTYPE html>
      <html>
        <head>
          <title>Печать фотографии</title>
          <style>
            body {
              margin: 0;
              display: flex;
              justify-content: center;
              align-items: center;
              min-height: 100vh;
            }
            img {
              max-width: 100%;
              max-height: 100vh;
              object-fit: contain;
            }
            @media print {
              img {
                max-width: 100%;
                max-height: 100vh;
              }
            }
          </style>
        </head>
        <body>
          <img src="${selectedImage.url}" onload="window.print()">
        </body>
      </html>
    `)

    printWindow.document.close()
  }

  const handleDragStart = (fieldId) => {
      setDraggedFieldId(fieldId)
    }

  const handleDragOver = (event, fieldId) => {
      event.preventDefault()
      setDragOverFieldId(fieldId)
    }

  const handleDrop = async (targetFieldId) => {
      if (
        draggedFieldId === null ||
        draggedFieldId === targetFieldId
      ) {
        setDraggedFieldId(null)
        setDragOverFieldId(null)
        return
      }

      const oldFields = [...fields]
      const newFields = [...fields]

      const draggedIndex = newFields.findIndex(
        field => field.id === draggedFieldId
      )
      const targetIndex = newFields.findIndex(
        field => field.id === targetFieldId
      )

      const [movedField] = newFields.splice(draggedIndex, 1)
      newFields.splice(targetIndex, 0, movedField)

      setFields(newFields)
      setDraggedFieldId(null)
      setDragOverFieldId(null)

      try {
        await reorderFields(
          table.id,
          newFields.map(field => field.id)
        )
      } catch (error) {
        setFields(oldFields)
        setError(error.message)
      }
    }

  useEffect(() => {
  async function loadFields() {
    try {
      setIsLoading(true)
      setError('')

      const [data, recordsData, overdueData] = await Promise.all([
        getFields(table.id),
        getRecords(table.id, 30, 0),
        getOverdueRecords(table.id),
      ])

      setFields(data)
      setRecords(recordsData.results)
      setRecordsOffset(recordsData.results.length)
      setHasMoreRecords(Boolean(recordsData.next))
      setOverdueRecords(overdueData.results)

      setNewRecordValues(getInitialRecordValues(data))

    } catch (error) {
      setError(error.message)
    } finally {
      setIsLoading(false)
    }
  }

  loadFields()
}, [table.id])

  useEffect(() => {
    function handleEscape(event) {
      if (event.key !== 'Escape') return

      if (isEditModalOpen && !isUpdatingRecord) {
        handleCancelEdit()
        return
      }

      if (isAddModalOpen && !isAddingRecord) {
        setIsAddModalOpen(false)
        setNewRecordValues(getInitialRecordValues(fields))
        setFieldErrors({})
        setError('')
        return
      }

      if (recordToDelete !== null && !isDeletingRecord) {
        setRecordToDelete(null)
        return
      }

      if (fieldToDelete !== null && !isDeletingField) {
        setFieldToDelete(null)
      }

      if (isOverdueModalOpen) {
        setIsOverdueModalOpen(false)
        return
      }

    }

    window.addEventListener('keydown', handleEscape)

    return () => {
      window.removeEventListener('keydown', handleEscape)
    }
  }, [
    isEditModalOpen,
    isUpdatingRecord,
    isAddModalOpen,
    isAddingRecord,
    isOverdueModalOpen,
    recordToDelete,
    isDeletingRecord,
    fieldToDelete,
    isDeletingField,
    fields,
  ])

  async function handleDeleteField() {
    if (!fieldToDelete) {
      return
    }

    try {
      setIsDeletingField(true)
      await deleteField(table.id, fieldToDelete.id)

      setFields((prevFields) =>
        prevFields.filter((field) => field.id !== fieldToDelete.id)
      )

      setFieldToDelete(null)
      setError('')
    } catch (error) {
      setError(error.message)
    } finally {
      setIsDeletingField(false)
    }
  }

  function getInputType(fieldType) {
    const inputTypes = {
      text: 'text',
      integer: 'number',
      decimal: 'number',
      date: 'date',
      datetime: 'datetime-local',
      phone: 'tel',
      email: 'email',
      url: 'url',
      image: 'image',
    }

    return inputTypes[fieldType] || 'text'
  }

  function getSafeUrl(value) {
    if (typeof value !== 'string' || !value.trim()) {
      return null
    }

    try {
      const url = new URL(value.trim())

      if (!['http:', 'https:'].includes(url.protocol)) {
        return null
      }

      return url.href
    } catch {
      return null
    }
  }

  function prepareRecordValues(values, fields) {
    const preparedValues = { ...values }

    fields.forEach(field => {
      if (
        field.field_type === 'datetime' &&
        preparedValues[field.name]
      ) {
        preparedValues[field.name] = new Date(
          preparedValues[field.name]
        ).toISOString()
      }
    })

    return preparedValues
  }

  function getFieldHint(field) {
    const hints = []

    // Подсказка в зависимости от типа поля
    switch (field.field_type) {
      case 'text':
        hints.push('Введите текст')
        break

      case 'integer':
        hints.push('Целое число')
        break

      case 'decimal':
        hints.push('Число, можно использовать дробную часть')
        break

      case 'date':
        hints.push('Выберите дату')
        break

      case 'datetime':
        hints.push('Выберите дату и время')
        break

      case 'phone':
        hints.push('Международный формат, например +79991234567')
        break

      case 'email':
        hints.push('Введите адрес, например user@example.com')
        break

      case 'boolean':
        hints.push('Выберите Да или Нет')
        break

      case 'url':
        hints.push('Введите ссылку, например https://example.com')
        break
    }

    // Числовые ограничения
    if (
      field.field_type === 'integer' ||
      field.field_type === 'decimal'
    ) {
      const min = field.settings?.min
      const max = field.settings?.max

      if (min !== undefined && max !== undefined) {
        hints.push(`от ${min} до ${max}`)
      } else if (min !== undefined) {
        hints.push(`не менее ${min}`)
      } else if (max !== undefined) {
        hints.push(`не более ${max}`)
      }
    }

    // Ограничения длины текста
    if (field.field_type === 'text') {
      const minLength = field.settings?.min_length
      const maxLength = field.settings?.max_length

      if (minLength !== undefined && maxLength !== undefined) {
        hints.push(`от ${minLength} до ${maxLength} символов`)
      } else if (minLength !== undefined) {
        hints.push(`не менее ${minLength} символов`)
      } else if (maxLength !== undefined) {
        hints.push(`не более ${maxLength} символов`)
      }
    }

    // Точность десятичного числа
    if (field.field_type === 'decimal') {
      const decimalPlaces = field.settings?.decimal_places

      if (decimalPlaces !== undefined) {
        hints.push(`знаков после запятой: ${decimalPlaces}`)
      }
    }

    // Обязательность поля
    if (!field.required) {
      hints.push('необязательное поле')
    }

    return hints.join(' · ')
  }

  function handleRecordChange(fieldName, value) {
    setNewRecordValues((prev) => ({
      ...prev,
      [fieldName]: value,
    }))

    setFieldErrors((prev) => {
      const updatedErrors = { ...prev }
      delete updatedErrors[fieldName]
      return updatedErrors
    })

    setEditFieldErrors((prev) => {
      const updatedErrors = { ...prev }
      delete updatedErrors[fieldName]
      return updatedErrors
    })
  }

  function handleTypedRecordChange(field, value) {
    if (field.field_type === 'boolean') {
      handleRecordChange(
        field.name,
        value === '' ? '' : value === 'true'
      )
      return
    }

    if (field.field_type === 'decimal' && value !== '') {
      const decimalPlaces = field.settings?.decimal_places ?? 2

      const parts = value.split('.')

      if (parts.length > 1 && parts[1].length > decimalPlaces) {
        return
      }
    }

    if (field.field_type === 'integer' && value !== '') {
      if (!/^-?\d*$/.test(value)) {
        return
      }
    }

    handleRecordChange(field.name, value)

    if (
      (field.field_type === 'integer' ||
        field.field_type === 'decimal') &&
      value !== '' &&
      Number.isFinite(Number(value))
    ) {
      let rangeError = ''

      const min = field.settings?.min
      const max = field.settings?.max
      const numericValue = Number(value)

      if (min !== undefined && numericValue < Number(min)) {
        rangeError = `Минимальное значение — ${min}.`
      }

      if (max !== undefined && numericValue > Number(max)) {
        rangeError = `Максимальное значение — ${max}.`
      }

      if (rangeError) {
        const updateErrors = prev => ({
          ...prev,
          [field.name]: [rangeError],
        })

        if (editingRecordId !== null) {
          setEditFieldErrors(updateErrors)
        } else {
          setFieldErrors(updateErrors)
        }
      }
    }
      // Проверка диапазона даты и времени

    if (
      (field.field_type === 'date' ||
        field.field_type === 'datetime') &&
      value !== ''
      ) {
      let rangeError = ''

      const min = field.settings?.min
      const max = field.settings?.max

      if (min && value < min) {
        rangeError =
          field.field_type === 'date'
            ? `Дата не может быть раньше ${min}.`
            : `Дата и время не могут быть раньше ${min}.`
      }

      if (max && value > max) {
        rangeError =
          field.field_type === 'date'
            ? `Дата не может быть позже ${max}.`
            : `Дата и время не могут быть позже ${max}.`
      }

      if (rangeError) {
        const updateErrors = prev => ({
          ...prev,
          [field.name]: [rangeError],
        })

        if (editingRecordId !== null) {
          setEditFieldErrors(updateErrors)
        } else {
          setFieldErrors(updateErrors)
        }
      }
    }
  }

  async function loadMoreRecords() {
    if (!hasMoreRecords || isLoadingMore) return

    try {
      setLoadMoreError('')
      setIsLoadingMore(true)

      const recordsData = await getRecords(table.id, 30, recordsOffset)

      setRecords((prevRecords) => [
        ...prevRecords,
        ...recordsData.results,
      ])

      setRecordsOffset((prevOffset) => prevOffset + recordsData.results.length)
      setHasMoreRecords(Boolean(recordsData.next))
    } catch (error) {
      setLoadMoreError(error.message)
    } finally {
      setIsLoadingMore(false)
    }
  }

  function handleRecordsScroll(event) {
    const container = event.currentTarget

    const isNearBottom =
      container.scrollTop + container.clientHeight >=
      container.scrollHeight - 100

    if (isNearBottom && !loadMoreError) {
      loadMoreRecords()
    }
  }

  function handleEditRecord(record) {
    setEditingRecordId(record.id)
    const currentFieldNames = new Set(fields.map(field => field.name))

    const currentValues = Object.fromEntries(
      Object.entries(record.values || {}).filter(([fieldName]) =>
        currentFieldNames.has(fieldName)
      )
    )

    setNewRecordValues(currentValues)
    setImageFiles({})
    setFileFiles({})
    setEditFieldErrors({})
    setEditError('')
    setError('')
    setIsEditModalOpen(true)
  }

  async function handleAddRecord() {
    try {
      setIsAddingRecord(true)

      setError('')
      setFieldErrors({})

      const preparedValues = prepareRecordValues(newRecordValues, fields)

      const newRecord = await createRecord(table.id, preparedValues, imageFiles, fileFiles)

      setRecords((prevRecords) => [newRecord, ...prevRecords])
      setRecordsOffset((prevOffset) => prevOffset + 1)
      setNewRecordValues(getInitialRecordValues(fields))
      setImageFiles({})
      setFileFiles({})
      setIsAddModalOpen(false)

    } catch (error) {
      if (error.details?.values) {
        setFieldErrors(error.details.values)
      } else {
        setError(error.message)
      }
    } finally {
      setIsAddingRecord(false)
    }
  }

  async function handleUpdateRecord() {
    try {
      setIsUpdatingRecord(true)
      setEditFieldErrors({})
      setEditError('')

      const preparedRecord = prepareRecordValues(newRecordValues, fields)

      const updatedRecord = await updateRecord(
        table.id,
        editingRecordId,
        preparedRecord,
        imageFiles,
        fileFiles
      )

      setRecords(
        records.map((record) =>
          record.id === editingRecordId
            ? updatedRecord
            : record
        )
      )



      const overdueData = await getOverdueRecords(table.id)
      setOverdueRecords(overdueData.results)

      setEditingRecordId(null)
      setNewRecordValues({})
      setIsEditModalOpen(false)
      setError('')
      setImageFiles({})
      setFileFiles({})

    } catch (error) {
      if (error.details?.values) {
        setEditFieldErrors(error.details.values)
      } else {
        setEditError(error.message)
      }
    } finally {
      setIsUpdatingRecord(false)
    }
  }

  function handleCancelEdit() {
    setIsEditModalOpen(false)
    setEditingRecordId(null)
    setNewRecordValues({})
    setEditFieldErrors({})
    setEditError('')
    setError('')
  }

  function handleDeleteRecord(recordId) {
    setRecordToDelete(recordId)
  }

  async function confirmDeleteRecord() {
    try {

      setIsDeletingRecord(true)
      await deleteRecord(table.id, recordToDelete)

      setRecords(
        records.filter((record) => record.id !== recordToDelete)
      )

      setRecordToDelete(null)
      setError('')
    } catch (error) {
      setError(error.message)
    } finally {
      setIsDeletingRecord(false)
    }
  }

  return (
    <div className="table-detail">

      <h2>{table.name}</h2>

      {error && <p>{error}</p>}

      {isLoading ? (
          <p>Загрузка данных...</p>
      ) : (
        <>

          <div className="records-actions">
            <button
              className={`overdue-button ${overdueRecords.length > 0 ? 'has-overdue' : ''}`}
              onClick={() => setIsOverdueModalOpen(true)}
            >
              Просроченные записи ({overdueRecords.length})
            </button>

            <button
              className="add-button"
              onClick={() => {
                setNewRecordValues(getInitialRecordValues(fields))
                setImageFiles({})
                setFileFiles({})
                setFieldErrors({})
                setError('')
                setIsAddModalOpen(true)
              }}
              disabled={fields.length === 0}
            >
              + Добавить запись
            </button>
          </div>

          {records.length === 0 ? (
            <p>В таблице пока нет записей.</p>
          ) : (
            <div className="table-wrapper"
            onScroll={handleRecordsScroll}
            >
              <table>
                <thead>
                  <tr>
                    <th className="row-number-column">#</th>

                    {fields.map((field) => (
                      <th
                        key={field.id}
                        draggable
                        onDragStart={() => handleDragStart(field.id)}
                        onDragOver={(event) => handleDragOver(event, field.id)}
                        onDrop={() => handleDrop(field.id)}
                        className={
                          dragOverFieldId === field.id
                            ? 'drag-over'
                            : ''
                        }
                      >
                        {field.label}
                      </th>
                    ))}

                    <th>Действия</th>
                  </tr>
                </thead>

                <tbody>
                  {records.map((record, index) => (
                    <tr
                      key={record.id}
                      className={
                        overdueRecords.some(item => item.id === record.id)
                          ? 'overdue-row'
                          : ''
                      }
                    >
                      <td className="row-number-column">{index + 1}</td>
                      {fields.map((field) => (
                        <td key={field.id}>
                          {field.field_type === 'image' ? (
                            <div className="table-images">
                              {(record.values[field.name] || []).map((image, index) => {
                                const thumbnail = image
                                  .replace(/^records\/images\//, 'records/thumbnails/')
                                  .replace(/\.[^.]+$/, '.webp')

                                return (
                                  <img
                                    key={`${image}-${index}`}
                                    src={`http://localhost:8000/media/${thumbnail}`}
                                    alt={`Изображение ${index + 1}`}
                                    onClick={() => {
                                      setZoomLevel(1)
                                      setSelectedImage({
                                        url: `http://localhost:8000/media/${image}`,
                                        recordId: record.id,
                                        fieldName: field.name,
                                        imagePath: image,
                                      })
                                    }}
                                    title="Открыть изображение"
                                  />
                                )
                              })}
                            </div>
                              ) : field.field_type === 'file' ? (
                                <div className="table-files">
                                  {(record.values[field.name] || []).map((filePath, fileIndex) => {
                                    const fileName = filePath.split('/').pop()

                                    return (
                                      <button
                                        key={`${filePath}-${fileIndex}`}
                                        type="button"
                                        className="table-file-link"
                                        onClick={() => {
                                          setSelectedDocument({
                                            recordId: record.id,
                                            fieldName: field.name,
                                            filePath,
                                            fileName,
                                          })
                                        }}
                                        title="Открыть документ"
                                      >
                                        {fileName}
                                      </button>
                                    )
                                  })}
                                </div>
                              ) : field.field_type === 'datetime' ? (
                                formatDateTime(record.values[field.name])
                              ) : field.field_type === 'url' ? (
                                getSafeUrl(record.values[field.name]) ? (
                                  <a
                                    className="table-link"
                                    href={getSafeUrl(record.values[field.name])}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    title={record.values[field.name]}
                                  >
                                    {record.values[field.name]}
                                  </a>
                                ) : (
                                  record.values[field.name]
                                )
                              ) : (
                                record.values[field.name]
                              )}
                        </td>
                      ))}

                      <td>
                        <button
                          className="edit-button"
                          onClick={() => handleEditRecord(record)}
                          title="Редактировать запись"
                        >
                          ✎
                        </button>

                        <button
                          className="delete-button"
                          onClick={() => handleDeleteRecord(record.id)}
                          title="Удалить запись"
                        >
                          ×
                        </button>
                      </td>

                    </tr>
                  ))}
                </tbody>
              </table>

              {isLoadingMore && (
                <div className="records-loading">
                  Загрузка записей...
                </div>
              )}

              {loadMoreError && (
                <div className="records-loading-error">
                  <span>{loadMoreError}</span>

                  <button
                    type="button"
                    onClick={loadMoreRecords}
                  >
                    Повторить
                  </button>
                </div>
              )}

            </div>
          )}

        {isAddModalOpen && (
          <div
            className="modal-overlay"
            onClick={() => {
              if (!isAddingRecord) {
                setIsAddModalOpen(false)
                setNewRecordValues(getInitialRecordValues(fields))
                setImageFiles({})
                setFileFiles({})
                setFieldErrors({})
                setError('')
              }
            }}
          >
            <div className="modal"
                 onClick={(event) => event.stopPropagation()}
            >
              <h3>Добавление записи</h3>

              <p className="required-hint">
                <span className="required-mark">*</span> — обязательное поле
              </p>

              <div className="record-form modal-record-form">
                {fields.map((field) => (
                  <div className="form-group" key={field.id}>
                    <label>
                      {field.label}
                      {field.required && (
                        <span className="required-mark"> *</span>
                      )}
                    </label>

                    <p className="field-hint">
                      {getFieldHint(field)}
                    </p>

                    {field.field_type === 'image' ? (
                      <>
                        <input
                          type="file"
                          accept="image/jpeg,image/png,image/webp"
                          multiple
                          onChange={event => {
                            const files = Array.from(event.target.files || [])

                              setImageFiles(prev => ({
                                ...prev,
                                [field.name]: [
                                  ...(prev[field.name] || []),
                                  ...files,
                                ],
                              }))

                            event.target.value = ''
                          }}
                        />

                        {imageFiles[field.name]?.length > 0 && (
                          <div className="selected-images">
                            {imageFiles[field.name].map((file, index) => (
                              <div
                                className="selected-image"
                                key={`${file.name}-${file.size}-${index}`}
                              >
                                <img
                                  src={URL.createObjectURL(file)}
                                  alt={file.name}
                                />

                                <button
                                  type="button"
                                  className="remove-image-button"
                                  onClick={() => {
                                    setImageFiles(prev => ({
                                      ...prev,
                                      [field.name]: prev[field.name].filter(
                                        (_, fileIndex) => fileIndex !== index
                                      ),
                                    }))
                                  }}
                                >
                                  ×
                                </button>

                                <span>{file.name}</span>
                              </div>
                            ))}
                          </div>
                        )}
                      </>

                    ) : field.field_type === 'file' ? (
                    <>
                      <input
                        type="file"
                        accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.odt,.ods,.odp"
                        multiple
                        onChange={event => {
                          const files = Array.from(event.target.files || [])

                          setFileFiles(prev => ({
                            ...prev,
                            [field.name]: [
                              ...(prev[field.name] || []),
                              ...files,
                            ],
                          }))

                          event.target.value = ''
                        }}
                      />

                      {fileFiles[field.name]?.length > 0 && (
                        <div className="selected-files">
                          {fileFiles[field.name].map((file, index) => (
                            <div
                              className="selected-file"
                              key={`${file.name}-${file.size}-${index}`}
                            >
                              <span>{file.name}</span>

                              <button
                                type="button"
                                className="remove-image-button"
                                onClick={() => {
                                  setFileFiles(prev => ({
                                    ...prev,
                                    [field.name]: prev[field.name].filter(
                                      (_, fileIndex) => fileIndex !== index
                                    ),
                                  }))
                                }}
                              >
                                ×
                              </button>
                            </div>
                          ))}
                        </div>
                      )}
                    </>

                    ) : field.field_type === 'boolean' ? (
                      <select
                        value={
                          newRecordValues[field.name] === undefined ||
                          newRecordValues[field.name] === ''
                            ? ''
                            : String(newRecordValues[field.name])
                        }
                        className={fieldErrors[field.name] ? 'input-error' : ''}
                        onChange={(event) =>
                          handleTypedRecordChange(field, event.target.value)
                        }
                      >
                        <option value="">Выберите значение</option>
                        <option value="true">Да</option>
                        <option value="false">Нет</option>
                      </select>
                    ) : (
                      <input
                        type={getInputType(field.field_type)}
                        step={
                          field.field_type === 'integer'
                            ? 1
                            : field.field_type === 'decimal'
                              ? 10 ** -(field.settings?.decimal_places ?? 2)
                              : 1
                        }
                        min={field.settings?.min}
                        max={field.settings?.max}
                        maxLength={
                          field.field_type === 'text'
                            ? field.settings?.max_length
                            : undefined
                        }
                        value={newRecordValues[field.name] ?? ''}
                        className={fieldErrors[field.name] ? 'input-error' : ''}
                        onKeyDown={(event) => {
                          if (
                            field.field_type === 'integer' &&
                            (event.key === '.' || event.key === ',')
                          ) {
                            event.preventDefault()
                          }
                        }}
                        onChange={(event) =>
                          handleTypedRecordChange(field, event.target.value)
                        }
                      />
                    )}

                    {fieldErrors[field.name] && (
                      <p className="field-error">
                        {fieldErrors[field.name][0]}
                      </p>
                    )}
                  </div>
                ))}
              </div>

              {error && <p className="field-error">{error}</p>}

              <div className="modal-actions">
                <button
                  className="cancel-button"
                  onClick={() => {
                    setIsAddModalOpen(false)
                    setNewRecordValues(getInitialRecordValues(fields))
                    setFieldErrors({})
                    setError('')
                  }}
                >
                  Отмена
                </button>

                <button
                  className="save-button"
                  onClick={handleAddRecord}
                  disabled={isAddingRecord}
                >
                  {isAddingRecord ? 'Добавление...' : 'Добавить'}
                </button>
              </div>
            </div>
          </div>
        )}

        {isEditModalOpen && (
          <div
              className="modal-overlay"
              onClick={() => {
                if (!isUpdatingRecord) {
                  handleCancelEdit()
                }
              }}
          >
            <div
                className="modal"
                onClick={(event) => event.stopPropagation()}>
              <h3>Редактирование записи</h3>

              <div className="record-form modal-record-form">
                {editError && (
                  <p className="field-error">{editError}</p>
                )}

                {fields.map((field) => (
                  <div className="form-group" key={field.id}>
                    <label>
                      {field.label}
                      {field.required && (
                        <span className="required-mark"> *</span>
                      )}
                    </label>

                      {field.field_type === 'image' ? (
                        <>
                          <input
                            type="file"
                            accept="image/jpeg,image/png,image/webp"
                            multiple
                            onChange={event => {
                              const files = Array.from(event.target.files || [])

                              setImageFiles(prev => ({
                                ...prev,
                                [field.name]: [
                                  ...(prev[field.name] || []),
                                  ...files,
                                ],
                              }))

                              event.target.value = ''
                            }}
                          />

                          {/* Уже сохранённые фотографии */}
                          {newRecordValues[field.name]?.length > 0 && (
                            <div className="selected-images">
                              {newRecordValues[field.name].map((image, index) => (
                                <div className="selected-image" key={`${image}-${index}`}>
                                  <img
                                    src={`http://localhost:8000/media/${image}`}
                                    alt={`Изображение ${index + 1}`}
                                  />

                                  <button
                                    type="button"
                                    className="remove-image-button"
                                    onClick={() => {
                                      setNewRecordValues(prev => ({
                                        ...prev,
                                        [field.name]: prev[field.name].filter(
                                          (_, imageIndex) => imageIndex !== index
                                        ),
                                      }))
                                    }}
                                  >
                                    ×
                                  </button>
                                </div>
                              ))}
                            </div>
                          )}

                          {/* Новые фотографии */}
                          {imageFiles[field.name]?.length > 0 && (
                            <div className="selected-images">
                              {imageFiles[field.name].map((file, index) => (
                                <div
                                  className="selected-image"
                                  key={`${file.name}-${file.size}-${index}`}
                                >
                                  <img
                                    src={URL.createObjectURL(file)}
                                    alt={file.name}
                                  />

                                  <button
                                    type="button"
                                    className="remove-image-button"
                                    onClick={() => {
                                      setImageFiles(prev => ({
                                        ...prev,
                                        [field.name]: prev[field.name].filter(
                                          (_, fileIndex) => fileIndex !== index
                                        ),
                                      }))
                                    }}
                                  >
                                    ×
                                  </button>

                                  <span>{file.name}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </>

                        ) : field.field_type === 'file' ? (
                      <>
                        {/* Уже сохранённые документы */}
                        {newRecordValues[field.name]?.length > 0 && (
                          <div className="selected-files">
                            {newRecordValues[field.name].map((filePath, index) => {
                              const fileName = filePath.split('/').pop()

                              return (
                                <div
                                  className="selected-file"
                                  key={`${filePath}-${index}`}
                                >
                                  <button
                                    type="button"
                                    className="file-download-button"
                                    onClick={async () => {
                                      try {
                                        const blob = await downloadRecordFile(
                                          table.id,
                                          editingRecordId,
                                          field.name,
                                          filePath
                                        )

                                        const url = URL.createObjectURL(blob)
                                        const link = document.createElement('a')

                                        link.href = url
                                        link.download = fileName
                                        document.body.appendChild(link)
                                        link.click()
                                        link.remove()

                                        URL.revokeObjectURL(url)
                                      } catch (error) {
                                        console.error(error)
                                      }
                                    }}
                                  >
                                    {fileName}
                                  </button>

                                  <button
                                    type="button"
                                    className="remove-file-button"
                                    onClick={() => {
                                      setNewRecordValues(prev => ({
                                        ...prev,
                                        [field.name]: prev[field.name].filter(
                                          (_, fileIndex) => fileIndex !== index
                                        ),
                                      }))
                                    }}
                                  >
                                    ×
                                  </button>
                                </div>
                              )
                            })}
                          </div>
                        )}

                        {/* Новые документы */}
                        {fileFiles[field.name]?.length > 0 && (
                          <div className="selected-files">
                            {fileFiles[field.name].map((file, index) => (
                              <div
                                className="selected-file"
                                key={`${file.name}-${file.size}-${index}`}
                              >
                                <span>{file.name}</span>

                                <button
                                  type="button"
                                  className="remove-file-button"
                                  onClick={() => {
                                    setFileFiles(prev => ({
                                      ...prev,
                                      [field.name]: prev[field.name].filter(
                                        (_, fileIndex) => fileIndex !== index
                                      ),
                                    }))
                                  }}
                                >
                                  ×
                                </button>
                              </div>
                            ))}
                          </div>
                        )}

                        <input
                          type="file"
                          accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.odt,.ods,.odp"
                          multiple
                          onChange={event => {
                            const files = Array.from(event.target.files || [])

                            setFileFiles(prev => ({
                              ...prev,
                              [field.name]: [
                                ...(prev[field.name] || []),
                                ...files,
                              ],
                            }))

                            event.target.value = ''
                          }}
                        />
                      </>


                      ) : field.field_type === 'boolean' ? (
                      <select
                        value={
                          newRecordValues[field.name] === undefined ||
                          newRecordValues[field.name] === ''
                            ? ''
                            : String(newRecordValues[field.name])
                        }
                        className={
                          editFieldErrors[field.name] ? 'input-error' : ''
                        }
                        onChange={(event) =>
                          handleTypedRecordChange(field, event.target.value)
                        }
                      >
                        <option value="">Выберите значение</option>
                        <option value="true">Да</option>
                        <option value="false">Нет</option>
                      </select>
                    ) : (
                      <input
                        type={getInputType(field.field_type)}
                        step={
                          field.field_type === 'integer'
                            ? 1
                            : field.field_type === 'decimal'
                              ? 10 ** -(field.settings?.decimal_places ?? 2)
                              : `1`
                        }
                        min={field.settings?.min}
                        max={field.settings?.max}
                        maxLength={
                          field.field_type === 'text'
                            ? field.settings?.max_length
                            : undefined
                        }
                        value={newRecordValues[field.name] ?? ''}
                        className={
                          editFieldErrors[field.name] ? 'input-error' : ''
                        }
                        onKeyDown={event => {
                          if (
                            field.field_type === 'integer' &&
                            (event.key === '.' || event.key === ',')
                          ) {
                            event.preventDefault()
                          }
                        }}
                        onChange={(event) =>
                          handleTypedRecordChange(field, event.target.value)
                        }
                      />
                    )}

                    {editFieldErrors[field.name] && (
                      <p className="field-error">
                        {editFieldErrors[field.name][0]}
                      </p>
                    )}
                  </div>
                ))}
              </div>

              <div className="modal-actions">
                <button
                  className="cancel-button"
                  onClick={handleCancelEdit}
                >
                  Отмена
                </button>

                <button
                  className="save-button"
                  onClick={handleUpdateRecord}
                  disabled={isUpdatingRecord}
                >
                  {isUpdatingRecord ? 'Сохранение...' : 'Сохранить'}
                </button>
              </div>
            </div>
          </div>
        )}

        {isOverdueModalOpen && (
          <div
            className="modal-overlay"
            onClick={() => setIsOverdueModalOpen(false)}
          >
            <div
              className="modal overdue-modal"
              onClick={(event) => event.stopPropagation()}
            >
              <h3>Просроченные записи ({overdueRecords.length})</h3>

              {overdueRecords.length === 0 ? (
                <p className="empty-state">
                  Просроченных записей нет.
                </p>
              ) : (
                <div className="table-wrapper">
                  <table>
                    <thead>
                      <tr>
                        {fields.map((field) => (
                          <th key={field.id}>{field.label}</th>
                        ))}
                      </tr>
                    </thead>

                    <tbody>
                      {overdueRecords.map((record) => (
                        <tr key={record.id} className="overdue-row">
                          {fields.map((field) => (
                            <td key={field.id}>
                              {field.field_type === 'boolean'
                                ? record.values[field.name] === true
                                  ? 'Да'
                                  : record.values[field.name] === false
                                    ? 'Нет'
                                    : ''
                                : field.field_type === 'datetime'
                                  ? formatDateTime(record.values[field.name])
                                  : field.field_type === 'url'
                                    ? getSafeUrl(record.values[field.name])
                                      ? (
                                        <a
                                          className="table-link"
                                          href={getSafeUrl(record.values[field.name])}
                                          target="_blank"
                                          rel="noopener noreferrer"
                                        >
                                          {record.values[field.name]}
                                        </a>
                                      )
                                      : record.values[field.name]
                                    : record.values[field.name]}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="modal-actions">
                <button
                  className="cancel-button"
                  onClick={() => setIsOverdueModalOpen(false)}
                >
                  Закрыть
                </button>
              </div>
            </div>
          </div>
        )}


        {recordToDelete !== null && (
          <div
            className="modal-overlay"
            onClick={() => {
              if (!isDeletingRecord) {
                setRecordToDelete(null)
              }
            }}
          >
            <div
              className="modal"
              onClick={(event) => event.stopPropagation()}
            >
              <h3>Удаление записи</h3>

              <p>Вы действительно хотите удалить эту запись?</p>

              <div className="modal-actions">
                <button
                  className="cancel-button"
                  onClick={() => setRecordToDelete(null)}
                >
                  Отмена
                </button>

                <button
                  className="confirm-button"
                  onClick={confirmDeleteRecord}
                  disabled={isDeletingRecord}
                >
                  {isDeletingRecord ? 'Удалить...' : 'Удалить'}
                </button>
              </div>
            </div>
          </div>
        )}

        {fieldToDelete !== null && (
          <div
            className="modal-overlay"
            onClick={() => {
              if (!isDeletingField) {
                setFieldToDelete(null)
              }
            }}
          >
            <div
              className="modal"
              onClick={(event) => event.stopPropagation()}
            >
              <h3>Удаление поля</h3>

              <p>
                Вы действительно хотите удалить поле
                «{fieldToDelete.label}»?
              </p>

              <div className="modal-actions">
                <button
                  className="cancel-button"
                  onClick={() => setFieldToDelete(null)}
                >
                  Отмена
                </button>

                <button
                  className="confirm-button"
                  onClick={handleDeleteField}
                  disabled={isDeletingField}
                >
                  {isDeletingField ? 'Удаление...' : 'Удалить'}
                </button>
              </div>
            </div>
          </div>
        )}

          {selectedImage && (
            <div
              className="image-viewer-overlay"
              onClick={closeImageViewer}
              onKeyDown={(event) => {
                if (event.key === 'Escape') {
                  setSelectedImage(null)
                }
              }}
            >
              <button
                type="button"
                className="image-viewer-close"
                onClick={(event) => {
                   event.stopPropagation()
                   closeImageViewer()
                 }}
                title="Закрыть"
              >
                <X size={24} strokeWidth={2} />
              </button>

                <div
                  className="image-viewer-controls"
                  onClick={(event) => event.stopPropagation()}
                >
                  <button type="button" onClick={zoomOut} title="Уменьшить">
                    <ZoomOut size={20} strokeWidth={1.8} />
                  </button>

                  <span>{Math.round(zoomLevel * 100)}%</span>

                  <button type="button" onClick={zoomIn} title="Увеличить">
                    <ZoomIn size={20} strokeWidth={1.8} />
                  </button>

                  <button
                    type="button"
                    onClick={handleSaveImage}
                    title="Скачать фотографию"
                  >
                    <Download size={20} strokeWidth={1.8} />
                  </button>

                  <button
                    type="button"
                    onClick={handlePrintImage}
                    title="Распечатать фотографию"
                  >
                    <Printer size={20} strokeWidth={1.8} />
                  </button>
                </div>

              <img
                src={selectedImage.url}
                alt="Увеличенное изображение"
                style={{ transform: `scale(${zoomLevel})` }}
                className="image-viewer-image"
                onClick={(event) => event.stopPropagation()}
              />
            </div>
          )}

        </>
      )}
      {selectedDocument && (
        <DocumentViewer
          document={selectedDocument}
          tableId={table.id}
          onClose={() => setSelectedDocument(null)}
          onDownload={handleDownloadDocument}
        />
      )}
    </div>
  )
}

export default TableDetail
