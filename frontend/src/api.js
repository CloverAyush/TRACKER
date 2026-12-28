const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

export const getToken = () => localStorage.getItem('tracker_token')

export const setToken = (token) => {
  if (token) localStorage.setItem('tracker_token', token)
  else localStorage.removeItem('tracker_token')
}

export async function apiRequest(path, options = {}) {
  if (!API_URL) throw new Error('VITE_API_URL is not configured.')

  const headers = new Headers(options.headers || {})
  const token = getToken()

  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (options.body && !(options.body instanceof URLSearchParams) && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_URL}${path}`, { ...options, headers })
  if (response.status === 204) return null

  const payload = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(payload.detail || 'Request failed.')
  return payload
}

export async function login(username, password) {
  const body = new URLSearchParams({ username, password })
  const payload = await apiRequest('/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  })
  setToken(payload.access_token)
  return payload
}

export function register(username, password) {
  return apiRequest('/register', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  })
}

export const getDailyPriorities = () => apiRequest('/daily-priorities')
export const getPriorities = () => apiRequest('/priorities')
export const getStatsOverview = () => apiRequest('/stats/overview')
export const createPriority = (name, rank) => apiRequest('/priorities', {
  method: 'POST',
  body: JSON.stringify({ name, rank: Number(rank) }),
})
export const updatePriority = (priorityId, payload) => apiRequest(`/priorities/${priorityId}`, {
  method: 'PATCH',
  body: JSON.stringify(payload),
})
export const deletePriority = (priorityId) => apiRequest(`/priorities/${priorityId}`, { method: 'DELETE' })
export const replaceDailyPriorities = (priorityIds) => apiRequest('/daily-priorities', {
  method: 'PUT',
  body: JSON.stringify({ priority_ids: priorityIds }),
})
export const getTasks = (priorityId) => apiRequest(`/tasks?priority_id=${encodeURIComponent(priorityId)}`)
export const createTask = (task) => apiRequest('/tasks', {
  method: 'POST',
  body: JSON.stringify(task),
})
export const updateTask = (taskId, payload) => apiRequest(`/tasks/${taskId}`, {
  method: 'PATCH',
  body: JSON.stringify(payload),
})
export const deleteTask = (taskId) => apiRequest(`/tasks/${taskId}`, { method: 'DELETE' })
export const completeTask = (taskId) => apiRequest(`/tasks/${taskId}/complete`, { method: 'POST' })
