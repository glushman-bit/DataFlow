export async function login(username, password) {
  const response = await fetch('/api/token/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      username: username,
      password: password,
    }),
  })

  if (!response.ok) {
    throw new Error('Неверное имя пользователя или пароль.')
  }

  return response.json()
}


export async function getTables(
  limit = 30,
  offset = 0,
  ordering = 'created_desc'
) {
  const response = await apiRequest(
    `/api/tables/?limit=${limit}&offset=${offset}&ordering=${ordering}`
  )

  if (!response.ok) throw new Error('Не удалось загрузить таблицы.')

  return response.json()
}


export async function createTable(name, description="") {
  const response = await apiRequest('/api/tables/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      name: name,
      description: description,
    }),
  })

  if (!response.ok) {
    throw new Error('Не удалось создать таблицу.')
  }

  return response.json()
}


export async function updateTable(tableId, tableData) {
  const response = await apiRequest(
    `/api/tables/${tableId}/`,
    {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(tableData),
    }
  )

  if (!response.ok) {
    const errorData = await response.json()

    const error = new Error('Не удалось обновить таблицу.')
    error.details = errorData

    throw error
  }

  return response.json()
}


export async function deleteTable(tableId) {
  const response = await apiRequest(
    `/api/tables/${tableId}/`,
    {
      method: 'DELETE',
    }
  )

  if (!response.ok) {
    throw new Error('Не удалось удалить таблицу.')
  }
}


export async function getFields(tableId) {
  const response = await apiRequest(`/api/tables/${tableId}/fields/`)

  if (!response.ok) {
    throw new Error('Не удалось загрузить поля таблицы.')
  }

  return response.json()
}


export async function reorderFields(tableId, fieldIds) {
  const response = await apiRequest(
    `/api/tables/${tableId}/fields/reorder/`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ field_ids: fieldIds }),
    }
  )

  if (!response.ok) {
    throw new Error('Не удалось изменить порядок полей.')
  }

  return response.json()
}


export async function createField(tableId, fieldData) {
  const response = await apiRequest(`/api/tables/${tableId}/fields/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(fieldData),
  })

  if (!response.ok) {
    const errorData = await response.json()

    const error = new Error('Не удалось создать поле.')
    error.details = errorData

    throw error
  }

  return response.json()
}


export async function updateField(tableId, fieldId, fieldData) {
  const response = await apiRequest(
    `/api/tables/${tableId}/fields/${fieldId}/`,
    {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(fieldData),
    }
  )

  if (!response.ok) {
    const errorData = await response.json()

    const errorMessage = Object.entries(errorData)
      .map(([field, messages]) => {
        const text = Array.isArray(messages)
          ? messages.join(' ')
          : String(messages)

        return `${field}: ${text}`
      })
      .join('\n')

    throw new Error(errorMessage || 'Не удалось обновить поле.')
  }

  return response.json()
}


export async function deleteField(tableId, fieldId) {
  const response = await apiRequest(
    `/api/tables/${tableId}/fields/${fieldId}/`,
    {
      method: 'DELETE',
    }
  )

  if (!response.ok) {
    throw new Error('Не удалось удалить поле.')
  }
}


export async function getRecords(tableId, limit = 30, offset = 0) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })

  const response = await apiRequest(
    `/api/tables/${tableId}/records/?${params}`
  )

  if (!response.ok) {
    throw new Error('Не удалось загрузить записи.')
  }

  return response.json()
}


export async function getOverdueRecords(tableId) {
  const response = await apiRequest(
    `/api/tables/${tableId}/records/overdue/`
  )

  if (!response.ok) {
    throw new Error('Не удалось загрузить просроченные записи.')
  }

  return response.json()
}


export async function createRecord(
  tableId,
  values,
  imageFiles = {},
  fileFiles = {}
) {
  const hasImages = Object.values(imageFiles).some(
    files => files.length > 0
  )

  const hasFiles = Object.values(fileFiles).some(
    files => files.length > 0
  )

  let body
  const headers = {}

  if (hasImages || hasFiles) {
    body = new FormData()
    body.append('values', JSON.stringify(values))

    Object.entries(imageFiles).forEach(([fieldName, files]) => {
      files.forEach(file => {
        body.append(`images_${fieldName}`, file)
      })
    })

    Object.entries(fileFiles).forEach(([fieldName, files]) => {
      files.forEach(file => {
        body.append(`files_${fieldName}`, file)
      })
    })
  } else {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify({ values })
  }

  const response = await apiRequest(`/api/tables/${tableId}/records/`, {
    method: 'POST',
    headers,
    body,
  })

  if (!response.ok) {
    await handleApiError(response, 'Не удалось создать запись.')
  }

  return response.json()
}


export async function deleteRecord(tableId, recordId) {
  const response = await apiRequest(
    `/api/tables/${tableId}/records/${recordId}/`,
    {
      method: 'DELETE',
    }
  )

  if (!response.ok) {
    throw new Error('Не удалось удалить запись.')
  }
}


async function handleApiError(response, defaultMessage) {
  const data = await response.json()

  const error = new Error(defaultMessage)
  error.details = data

  throw error
}


export async function updateRecord(
  tableId,
  recordId,
  values,
  imageFiles = {},
  fileFiles = {}
) {
  const hasImages = Object.values(imageFiles).some(
    files => files.length > 0
  )

  const hasFiles = Object.values(fileFiles).some(
    files => files.length > 0
  )

  let body
  const headers = {}

  if (hasImages || hasFiles) {
    body = new FormData()
    body.append('values', JSON.stringify(values))

    Object.entries(imageFiles).forEach(([fieldName, files]) => {
      files.forEach(file => {
        body.append(`images_${fieldName}`, file)
      })
    })

    Object.entries(fileFiles).forEach(([fieldName, files]) => {
      files.forEach(file => {
        body.append(`files_${fieldName}`, file)
      })
    })
  } else {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify({ values })
  }

  const response = await apiRequest(
    `/api/tables/${tableId}/records/${recordId}/`,
    {
      method: 'PATCH',
      headers,
      body,
    }
  )

  if (!response.ok) {
    await handleApiError(response, 'Не удалось обновить запись.')
  }

  return response.json()
}


export async function refreshAccessToken() {
  const refresh = localStorage.getItem('refresh')

  const response = await fetch('/api/token/refresh/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      refresh: refresh,
    }),
  })

  if (!response.ok) {
    throw new Error('Не удалось обновить токен.')
  }

  const data = await response.json()

  localStorage.setItem('access', data.access)

  return data.access
}


async function apiRequest(url, options = {}) {
  let token = localStorage.getItem('access')

  let response = await fetch(url, {
    ...options,
    headers: {
      ...options.headers,
      Authorization: `Bearer ${token}`,
    },
  })

  if (response.status === 401) {
    token = await refreshAccessToken()

    response = await fetch(url, {
      ...options,
      headers: {
        ...options.headers,
        Authorization: `Bearer ${token}`,
      },
    })
  }

  return response
}


export async function downloadRecordImage(tableId, recordId, fieldName, imagePath) {
  const params = new URLSearchParams({
    field: fieldName,
    path: imagePath,
  })

  const response = await apiRequest(
    `/api/tables/${tableId}/records/${recordId}/download-image/?${params}`
  )

  if (!response.ok) {
    throw new Error('Не удалось скачать изображение.')
  }

  return response.blob()
}


export async function downloadRecordFile(tableId, recordId, fieldName, filePath) {
  const params = new URLSearchParams({
    field: fieldName,
    path: filePath,
  })

  const response = await apiRequest(
    `/api/tables/${tableId}/records/${recordId}/download-file/?${params}`
  )

  if (!response.ok) {
    throw new Error('Не удалось скачать документ.')
  }

  return response.blob()
}
