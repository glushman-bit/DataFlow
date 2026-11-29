import { useState, useEffect } from 'react'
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

  useEffect(() => {
    async function loadTables() {
      try {
        const data = await getTables()

        setTables(data)
      } catch (error) {
        console.error(error.message)
      }
    }

    loadTables()
  }, [])


  async function handleAddTable() {
    const name = newTableName.trim()

    if (!name) {
      return
    }

    try {
      const description = newTableDescription.trim()
      const newTable = await createTable(name, description)

      setTables((prevTables) => [...prevTables, newTable])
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

              <div className="tables-list">
                <div className="tables-header">
                  <span>Название таблицы</span>
                  <span>Описание</span>
                  <span>Действия</span>
                </div>

                {tables.map((table) => (
                    <div className="table-row" key={table.id}>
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
                            title="Удалить запись"
                        >
                          ×
                        </button>
                      </div>
                    </div>
                ))}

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
