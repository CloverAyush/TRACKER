import { useEffect, useMemo, useState } from 'react'
import { completeTask, createTask, deleteTask, getTasks, updateTask } from '../api.js'

const pointsByDifficulty = { easy: 15, medium: 30, hard: 50 }
const filters = ['all', 'pending', 'completed']

function sortedPriorities(priorities) {
  return [...priorities].sort((a, b) => a.rank - b.rank || a.p_id - b.p_id)
}

export default function TasksScreen({ allPriorities, loading: prioritiesLoading, error: prioritiesError, onRefresh }) {
  const [selectedId, setSelectedId] = useState('')
  const [tasks, setTasks] = useState([])
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [editingId, setEditingId] = useState(null)

  const selectedPriority = allPriorities.find((priority) => String(priority.p_id) === String(selectedId))

  async function loadTasks(priorityId = selectedId) {
    if (!priorityId) {
      setTasks([])
      return
    }
    setLoading(true)
    setError('')
    try {
      setTasks(await getTasks(priorityId))
    } catch (loadError) {
      setError(loadError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (selectedId) loadTasks(selectedId)
  }, [selectedId])

  const visibleTasks = useMemo(() => tasks.filter((task) => (
    filter === 'all' || (filter === 'completed' && task.is_completed) || (filter === 'pending' && !task.is_completed)
  )), [filter, tasks])

  function showSuccess(text) {
    setMessage(text)
    window.setTimeout(() => setMessage(''), 3000)
  }

  async function refreshAfterMutation(successMessage) {
    await loadTasks()
    await onRefresh()
    showSuccess(successMessage)
  }

  async function handleCreate(title, difficulty) {
    if (!selectedPriority) return
    setBusy(true)
    setError('')
    try {
      await createTask({ title, priority_id: selectedPriority.p_id, difficulty })
      setCreateOpen(false)
      await refreshAfterMutation('TASK CREATED.')
    } catch (createError) {
      setError(createError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleEdit(taskId, title, difficulty) {
    setBusy(true)
    setError('')
    try {
      await updateTask(taskId, { title, difficulty })
      setEditingId(null)
      await refreshAfterMutation('TASK UPDATED.')
    } catch (updateError) {
      setError(updateError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleComplete(taskId) {
    setBusy(true)
    setError('')
    try {
      await completeTask(taskId)
      await refreshAfterMutation('TASK COMPLETED.')
    } catch (completeError) {
      setError(completeError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleDelete(task) {
    if (!window.confirm(`DELETE TASK "${task.title}"? THIS CANNOT BE UNDONE.`)) return
    setBusy(true)
    setError('')
    try {
      await deleteTask(task.id)
      await refreshAfterMutation('TASK DELETED.')
    } catch (deleteError) {
      setError(deleteError.message)
    } finally {
      setBusy(false)
    }
  }

  if (prioritiesLoading && !allPriorities.length) return <div className="state-message">SYNCING PRIORITIES...</div>

  return <>
    <div className="tasks-heading">
      <div className="section-heading screen-heading"><span aria-hidden="true">›</span><h1>{selectedPriority ? `Tasks / ${selectedPriority.name}` : 'Tasks'}</h1><i /></div>
      <label className="priority-selector">SELECT PRIORITY
        <select value={selectedId} onChange={(event) => { setSelectedId(event.target.value); setCreateOpen(false); setEditingId(null); setFilter('all'); setError('') }}>
          <option value="">-- SELECT PRIORITY --</option>
          {sortedPriorities(allPriorities).map((priority) => <option key={priority.p_id} value={priority.p_id}>[{priority.rank}] {priority.name}</option>)}
        </select>
      </label>
    </div>
    {(error || prioritiesError) && <div className="inline-error error-message">{error || prioritiesError}</div>}
    {message && <div className="inline-success success-message">{message}</div>}

    {!selectedPriority ? <div className="state-message task-empty">SELECT A PRIORITY TO VIEW ITS TASKS.</div> : <>
      <div className="task-toolbar">
        <div className="filter-group" role="group" aria-label="Task filter">
          {filters.map((item) => <button key={item} className={filter === item ? 'filter-button active' : 'filter-button'} type="button" onClick={() => setFilter(item)}>{item.toUpperCase()}</button>)}
        </div>
        <button className="primary-button create-task-button" type="button" onClick={() => setCreateOpen((open) => !open)} disabled={busy}>+ CREATE TASK</button>
      </div>
      {createOpen && <TaskForm mode="create" busy={busy} onCancel={() => setCreateOpen(false)} onSubmit={handleCreate} />}
      {loading && <div className="state-message">LOADING TASKS...</div>}
      {!loading && !visibleTasks.length && <div className="state-message">NO {filter.toUpperCase()} TASKS FOR {selectedPriority.name.toUpperCase()}.</div>}
      {!loading && visibleTasks.length > 0 && <section className="task-list-main" aria-label={`${selectedPriority.name} tasks`}>
        {visibleTasks.map((task) => editingId === task.id
          ? <TaskForm key={task.id} mode="edit" task={task} busy={busy} onCancel={() => setEditingId(null)} onSubmit={(title, difficulty) => handleEdit(task.id, title, difficulty)} />
          : <TaskRow key={task.id} task={task} busy={busy} onComplete={handleComplete} onEdit={() => setEditingId(task.id)} onDelete={() => handleDelete(task)} />)}
      </section>}
    </>}
  </>
}

function TaskRow({ task, busy, onComplete, onEdit, onDelete }) {
  const points = pointsByDifficulty[task.difficulty] || 0
  return <article className={task.is_completed ? 'managed-task completed' : 'managed-task'}>
    <div className="managed-task-top"><div className="task-title-block"><span className="task-status">{task.is_completed ? '[DONE]' : '[PENDING]'}</span><h2>{task.title}</h2></div><span className="task-points">+{points}</span></div>
    <div className="managed-task-meta"><span>{task.difficulty.toUpperCase()} / {points} EQ</span><span>{task.is_completed ? 'COMPLETED' : 'IN QUEUE'}</span></div>
    <div className="task-actions">
      {!task.is_completed && <button className="primary-button small-button" type="button" onClick={() => onComplete(task.id)} disabled={busy}>COMPLETE</button>}
      <button className="secondary-button small-button" type="button" onClick={onEdit} disabled={busy}>EDIT</button>
      <button className="danger-outline-button small-button" type="button" onClick={onDelete} disabled={busy}>DELETE</button>
    </div>
  </article>
}

function TaskForm({ mode, task, busy, onCancel, onSubmit }) {
  const [title, setTitle] = useState(task?.title || '')
  const [difficulty, setDifficulty] = useState(task?.difficulty || 'medium')
  const [error, setError] = useState('')

  function submit(event) {
    event.preventDefault()
    const cleanTitle = title.trim()
    if (!cleanTitle) {
      setError('TITLE IS REQUIRED.')
      return
    }
    setError('')
    onSubmit(cleanTitle, difficulty)
  }

  return <form className="task-form" onSubmit={submit}>
    <label>TITLE<input value={title} onChange={(event) => setTitle(event.target.value)} maxLength="255" required autoFocus={mode === 'create'} /></label>
    <label>DIFFICULTY<select value={difficulty} onChange={(event) => setDifficulty(event.target.value)}><option value="easy">EASY / 15 EQ</option><option value="medium">MEDIUM / 30 EQ</option><option value="hard">HARD / 50 EQ</option></select></label>
    <div className="form-actions"><button className="primary-button small-button" type="submit" disabled={busy}>{mode === 'create' ? 'CREATE' : 'SAVE'}</button><button className="secondary-button small-button" type="button" onClick={onCancel} disabled={busy}>CANCEL</button></div>
    {error && <p className="error-message form-error">{error}</p>}
  </form>
}
