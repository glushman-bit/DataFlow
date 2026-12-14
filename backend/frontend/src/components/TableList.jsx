import { useState, useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import TableDetail from './TableDetail'
import { getTables, createTable, deleteTable } from '../api/tables'


function TableList({
    isCreateModalOpen,
    onCloseCreateModal,
    selectedTable,
    setSelectedTable,
    setRecentTables,
    onTableCreated
  }) {
  const [tables, setTables] = useState([])
  const [newTableName, setNewTableName] = useState('')
  const [newTableDescription, setNewTableDescription] = useState('')
  const [tableToDelete, setTableToDelete] = useState(null)
  const [isLoading, setIsLoading] = useState(false)    // isLoading — выполняется ли запрос
  const [hasMore, setHasMore] = useState(true)    // hasMore — остались ли ещё таблицы для загрузки
  const [nextOffset, setNextOffset] = useState(0)   // nextOffset — с какой позиции загружать следующую порцию
  const tablesContainerRef = useRef(null)
  const observerTargetRef = useRef(null)
  const [ordering, setOrdering] = useState(
      () => localStorage.getItem('tablesOrdering') || 'created_desc'
  )
  const [loadMoreError, setLoadMoreError] = useState('')
  const isLoadingMoreRef = useRef(false)  // isLoadingMoreRef не позволит запустить несколько запросов подгрузки одновременно.
  const requestIdRef = useRef(0)  // requestIdRef позволит отличать актуальные запросы от устаревших при смене сортировки.

  useEffect(() => {
    localStorage.setItem('tablesOrdering', ordering)
  }, [ordering])

  useEffect(() => {
  const requestId = ++requestIdRef.current

  isLoadingMoreRef.current = false

  async function loadTables() {
    setIsLoading(true)
    setTables([])
    setNextOffset(0)
    setHasMore(true)
    setLoadMoreError('')

    try {
      const data = await getTables(30, 0, ordering)

      if (requestId !== requestIdRef.current) {
        return
      }

      setTables(data.results)
      setNextOffset(data.results.length)
      setHasMore(data.next !== null)

    } catch (error) {
      if (requestId === requestIdRef.current) {
        console.error(error.message)
      }
    } finally {
      if (requestId === requestIdRef.current) {
        setIsLoading(false)
      }
    }
  }

  loadTables()

  return () => {
    if (requestId === requestIdRef.current) {
      requestIdRef.current += 1
    }
  }
}, [ordering])

  async function retryLoadTables() {
    setLoadMoreError('')
  }

useEffect(() => {
  const container = tablesContainerRef.current
  const target = observerTargetRef.current

  if (!container || !target || !hasMore || isLoading || loadMoreError) {
    return
  }

  const requestId = requestIdRef.current

  const observer = new IntersectionObserver(
    async (entries) => {
      if (
        !entries[0].isIntersecting ||
        isLoadingMoreRef.current ||
        requestId !== requestIdRef.current
      ) {
        return
      }

      isLoadingMoreRef.current = true

      try {
        setIsLoading(true)

        const data = await getTables(30, nextOffset, ordering)

        if (requestId !== requestIdRef.current) {
          return
        }

        setTables((prevTables) => {
          const existingIds = new Set(
            prevTables.map((table) => table.id)
          )

          const newTables = data.results.filter(
            (table) => !existingIds.has(table.id)
          )

          return [...prevTables, ...newTables]
        })

        setNextOffset((prevOffset) => prevOffset + data.results.length)
        setHasMore(data.next !== null)

      } catch (error) {
        if (requestId === requestIdRef.current) {
          setLoadMoreError(error.message)
        }
      } finally {
        if (requestId === requestIdRef.current) {
          isLoadingMoreRef.current = false
          setIsLoading(false)
        }
      }
    },
    {
      root: container,
      rootMargin: '100px',
      threshold: 0,
    }
  )

  observer.observe(target)

  return () => observer.disconnect()
}, [hasMore, isLoading, nextOffset, ordering, loadMoreError])


  async function handleAddTable() {
    const name = newTableName.trim()

    if (!name) {
      return
    }

    try {
      const description = newTableDescription.trim()
      const newTable = await createTable(name, description)

      setTables((prevTables) => [
        newTable,
        ...prevTables.filter((table) => table.id !== newTable.id),
      ])
      setNewTableName('')
      setNewTableDescription('')
      onCloseCreateModal()
      onTableCreated(newTable)

    } catch (error) {
      console.error(error.message)
    }
  }

  async function handleDeleteTable() {
    if (!tableToDelete) {
      return
    }

    try {
      await deleteTable(tableToDelete.id)

      setTables((prevTables) =>
          prevTables.filter((table) => table.id !== tableToDelete.id)
      )

      setTableToDelete(null)
    } catch (error) {
      console.error(error.message)
    }
  }

  const createTableModal = isCreateModalOpen
    ? createPortal(
        <div className="modal-overlay">
          <div className="modal">
            <h3>Создание таблицы</h3>

            <input
                type="text"
                placeholder="Название таблицы"
                value={newTableName}
                onChange={(event) => setNewTableName(event.target.value)}
            />

            <textarea
                placeholder="Описание таблицы (необязательно)"
                value={newTableDescription}
                onChange={(event) => setNewTableDescription(event.target.value)}
            />

            <div className="modal-actions">
              <button
                  className="cancel-button"
                  onClick={onCloseCreateModal}
              >
                Отмена
              </button>

              <button
                  className="confirm-button"
                  onClick={handleAddTable}
              >
                Создать
              </button>
            </div>
          </div>
        </div>,
        document.body
    )
    : null


  return (
      <>
        {selectedTable ? (
            <TableDetail
                table={selectedTable}
            />
        ) : (
            <div className="table-list">
              <h2>Мои таблицы</h2>

              <div className="tables-sorting">
                <label htmlFor="table-ordering">Сортировка:</label>

                <select
                  id="table-ordering"
                  value={ordering}
                  onChange={(event) => setOrdering(event.target.value)}
                >
                  <option value="created_desc">Новые сначала</option>
                  <option value="created_asc">Старые сначала</option>
                  <option value="name_asc">Название А–Я</option>
                  <option value="name_desc">Название Я–А</option>
                </select>
              </div>

              <div className="tables-list" ref={tablesContainerRef}>
                <div className="tables-header">
                  <span>#</span>
                  <span>Название таблицы</span>
                  <span>Описание</span>
                  <span>Действия</span>
                </div>

                {tables.map((table, index) => (
                    <div className="table-row" key={table.id}>
                      <span className="table-index">
                        {index + 1}
                      </span>
                      <span
                          className="table-name"
                          onClick={() => {
                            setSelectedTable(table)
                            setRecentTables((prev) => [
                              table,
                              ...prev.filter((item) => item.id !== table.id)
                            ].slice(0, 3))
                          }}
                      >
                        {table.name}
                      </span>

                      <span className="table-description">
                    {table.description || '—'}
                  </span>

                      <div className="table-actions">
                        <button
                            className="delete-button"
                            onClick={(event) => {
                              event.stopPropagation()
                              setTableToDelete(table)
                            }}
                            title="Удалить таблицу"
                        >
                          ×
                        </button>
                      </div>
                    </div>
                ))}

                <div ref={observerTargetRef} />

                {isLoading && <p>Загрузка таблиц...</p>}

                {loadMoreError && (
                  <div className="tables-loading-error">
                    <span>{loadMoreError}</span>

                    <button
                      type="button"
                      onClick={retryLoadTables}
                    >
                      Повторить
                    </button>
                  </div>
                )}

                {tableToDelete && (
                    <div className="modal-overlay">
                      <div className="modal">
                        <h3>Удаление таблицы</h3>

                        <p>
                          Вы действительно хотите удалить таблицу
                          «<strong>{tableToDelete.name}</strong>»?
                        </p>

                        <div className="modal-actions">
                          <button
                              className="cancel-button"
                              onClick={() => setTableToDelete(null)}
                          >
                            Отмена
                          </button>

                          <button
                              className="confirm-button"
                              onClick={handleDeleteTable}
                          >
                            Удалить
                          </button>
                        </div>
                      </div>
                    </div>
                )}

              </div>
            </div>
        )}

        {createTableModal}

      </>
    )
  }
export default TableList
