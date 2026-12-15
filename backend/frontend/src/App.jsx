import { useState } from 'react'
import './App.css'
import TableList from './components/TableList'
import Login from './components/Login'
import Settings from './components/Settings'


function App() {
  const [activePage, setActivePage] = useState('tables')
  const [selectedTable, setSelectedTable] = useState(null)
  const [recentTables, setRecentTables] = useState([])
  const [settingsTableId, setSettingsTableId] = useState('')
  const [tablesOrdering, setTablesOrdering] = useState(
    () => localStorage.getItem('tablesOrdering') || 'created_desc'
  )
  const [isSidebarOpen, setIsSidebarOpen] = useState(true)
  const [isCreateTableModalOpen, setIsCreateTableModalOpen] = useState(false)
  const [isAuthenticated, setIsAuthenticated] = useState(() => {
    return Boolean(localStorage.getItem('access'))
  })

  function handleLogin(tokens) {
    localStorage.setItem('access', tokens.access)
    localStorage.setItem('refresh', tokens.refresh)

    setIsAuthenticated(true)
  }

  function handleLogout() {
    localStorage.removeItem('access')
    localStorage.removeItem('refresh')

    setIsAuthenticated(false)
  }

  return (
      <>
        {!isAuthenticated ? (
            <Login onLogin={handleLogin} />
        ) : (
            <div className="app">
              <header className="header">
                <h1>DataFlow</h1>
                <span>Универсальная система пользовательских таблиц</span>

                <button onClick={handleLogout}>
                  Выйти
                </button>
              </header>

              <div className="main">
                <aside className={`sidebar ${isSidebarOpen ? '' : 'sidebar-collapsed'}`}>
                  <div className="sidebar-header">
                    {isSidebarOpen && <h2>Навигация</h2>}

                    <button
                      className="sidebar-toggle"
                      onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                      title={isSidebarOpen ? 'Скрыть меню' : 'Показать меню'}
                    >
                      {isSidebarOpen ? '☰' : '☰'}
                    </button>
                  </div>

                  {isSidebarOpen && (
                    <nav>
                      <ul>
                        <li
                          className={activePage === 'tables' ? 'active' : ''}
                          onClick={() => {
                            setSelectedTable(null)
                            setActivePage('tables')
                          }}
                        >
                          Мои таблицы


                          <button
                            className="add-table-menu-button"
                            onClick={(event) => {
                              event.stopPropagation()
                              setSelectedTable(null)
                              setActivePage('tables')
                            }}
                          >
                            Список таблиц
                          </button>

                          {recentTables.map((table) => (
                            <button
                              key={table.id}
                              className="add-table-menu-button"
                              title={`Открыть таблицу «${table.name}»`}
                              onClick={(event) => {
                                event.stopPropagation()
                                setSelectedTable(table)
                                setActivePage('tables')
                              }}
                            >
                              <span className="last-table-icon">◷ </span>
                              <span>{table.name}</span>
                            </button>
                          ))}

                          {activePage === 'tables' && (
                            <button
                              className="add-table-menu-button"
                              onClick={(event) => {
                                event.stopPropagation()
                                setIsCreateTableModalOpen(true)
                              }}
                            >
                              + Добавить таблицу
                            </button>
                          )}
                        </li>

                        <li
                            className={activePage === 'settings' ? 'active' : ''}
                            onClick={() => setActivePage('settings')}
                        >
                          Настройки таблиц
                        </li>
                      </ul>
                    </nav>
                  )}

                </aside>

                <main className="content">
                  {activePage === 'tables' && (
                    <TableList
                      ordering={tablesOrdering}
                      onOrderingChange={setTablesOrdering}
                      isCreateModalOpen={isCreateTableModalOpen}
                      onCloseCreateModal={() => setIsCreateTableModalOpen(false)}
                      selectedTable={selectedTable}
                      onTableCreated={(table) => {
                        setSettingsTableId(String(table.id))
                        setActivePage('settings')
                      }}
                      setSelectedTable={setSelectedTable}
                      setRecentTables={setRecentTables}
                    />
                  )}

                  {activePage === 'settings' && (
                    <Settings
                        initialTableId={settingsTableId}
                        ordering={tablesOrdering}
                    />
                  )}
                </main>
              </div>
            </div>
        )}
      </>
  )
}

export default App
