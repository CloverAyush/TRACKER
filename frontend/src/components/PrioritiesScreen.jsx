import { useEffect, useMemo, useState } from 'react'
import {
  createPriority,
  deletePriority,
  replaceDailyPriorities,
  updatePriority,
} from '../api.js'

function byRank(items) {
  return [...items].sort((a, b) => a.rank - b.rank || a.p_id - b.p_id)
}

function todayStats(priority, dailyData) {
  const selected = (dailyData?.priorities || []).find((item) => item.p_id === priority.p_id)
  const total = selected?.tasks_assigned || 0
  const completed = selected?.tasks_completed || 0
  return { total, completed, percentage: total ? Math.round((completed / total) * 100) : 0 }
}

export default function PrioritiesScreen({ allPriorities, dailyData, loading, error, onRefresh }) {
  const selectedToday = useMemo(
    () => byRank((dailyData?.priorities || []).map((item) => allPriorities.find((priority) => priority.p_id === item.p_id)).filter(Boolean)),
    [allPriorities, dailyData],
  )
  const selectedIds = useMemo(() => new Set(selectedToday.map((priority) => priority.p_id)), [selectedToday])
  const [selectionOpen, setSelectionOpen] = useState(false)
  const [selectionDraft, setSelectionDraft] = useState([])
  const [editingId, setEditingId] = useState(null)
  const [createOpen, setCreateOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [screenError, setScreenError] = useState('')

  useEffect(() => {
    if (!selectionOpen) setSelectionDraft([])
  }, [selectionOpen])

  function reportSuccess(text) {
    setScreenError('')
    setMessage(text)
    window.setTimeout(() => setMessage(''), 3000)
  }

  async function saveSelection(priorityIds) {
    setBusy(true)
    setScreenError('')
    try {
      await replaceDailyPriorities(priorityIds)
      await onRefresh()
      setSelectionOpen(false)
      reportSuccess("TODAY'S PRIORITIES UPDATED.")
    } catch (saveError) {
      setScreenError(saveError.message)
    } finally {
      setBusy(false)
    }
  }

  function openSelection() {
    setSelectionDraft([])
    setScreenError('')
    setSelectionOpen(true)
  }

  async function removeFromToday(priorityId) {
    await saveSelection(selectedToday.filter((priority) => priority.p_id !== priorityId).map((priority) => priority.p_id))
  }

  async function handleCreate(name, rank) {
    setBusy(true)
    setScreenError('')
    try {
      await createPriority(name, rank)
      await onRefresh()
      setCreateOpen(false)
      reportSuccess('PRIORITY CREATED.')
    } catch (createError) {
      setScreenError(createError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleUpdate(priorityId, name, rank) {
    const duplicate = allPriorities.some((priority) => priority.p_id !== priorityId && priority.rank === Number(rank))
    if (duplicate) {
      setScreenError('RANK ALREADY EXISTS. CHOOSE A DIFFERENT RANK.')
      return
    }
    setBusy(true)
    setScreenError('')
    try {
      await updatePriority(priorityId, { name, rank: Number(rank) })
      await onRefresh()
      setEditingId(null)
      reportSuccess('PRIORITY UPDATED.')
    } catch (updateError) {
      setScreenError(updateError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleDelete(priority) {
    if (!window.confirm(`DELETE PRIORITY "${priority.name}"? THIS CANNOT BE UNDONE.`)) return
    setBusy(true)
    setScreenError('')
    try {
      await deletePriority(priority.p_id)
      await onRefresh()
      reportSuccess('PRIORITY DELETED.')
    } catch (deleteError) {
      setScreenError(deleteError.message)
    } finally {
      setBusy(false)
    }
  }

  if (loading && !allPriorities.length) return <div className="state-message">SYNCING PRIORITIES...</div>

  return <>
    <div className="screen-heading-row">
      <div className="section-heading screen-heading"><span aria-hidden="true">›</span><h1>Today's Priorities</h1><i /></div>
      <button className="primary-button compact-action" type="button" onClick={openSelection} disabled={busy}>ADD TODAY'S PRIORITIES</button>
    </div>
    {(error || screenError) && <div className="inline-error error-message">{screenError || error}</div>}
    {message && <div className="inline-success success-message">{message}</div>}

    <section className="priority-section" aria-labelledby="today-priorities-heading">
      <h2 id="today-priorities-heading" className="visually-hidden">Today's selected priorities</h2>
      {!selectedToday.length && <div className="state-message">NO PRIORITIES SELECTED FOR TODAY.</div>}
      <div className="today-priority-list">
        {selectedToday.map((priority) => <TodayPriorityRow key={priority.p_id} priority={priority} dailyData={dailyData} onRemove={removeFromToday} busy={busy} />)}
      </div>
    </section>

    <div className="section-heading manage-heading"><span aria-hidden="true">›</span><h1>Manage Priorities</h1><i /></div>
    <button className="primary-button create-action" type="button" onClick={() => setCreateOpen((open) => !open)} disabled={busy}>+ CREATE PRIORITY</button>
    {createOpen && <PriorityForm mode="create" busy={busy} onCancel={() => setCreateOpen(false)} onSubmit={handleCreate} />}
    <section className="manage-list" aria-label="Manage priorities">
      {!allPriorities.length && <div className="state-message">NO PERMANENT PRIORITIES.<br />CREATE ONE TO GET STARTED.</div>}
      {byRank(allPriorities).map((priority) => editingId === priority.p_id
        ? <PriorityForm key={priority.p_id} mode="edit" priority={priority} busy={busy} onCancel={() => setEditingId(null)} onSubmit={(name, rank) => handleUpdate(priority.p_id, name, rank)} />
        : <ManagePriorityRow key={priority.p_id} priority={priority} onEdit={() => setEditingId(priority.p_id)} onDelete={() => handleDelete(priority)} busy={busy} />)}
    </section>

    {selectionOpen && <SelectionSheet
      available={byRank(allPriorities.filter((priority) => !selectedIds.has(priority.p_id)))}
      selected={selectedToday}
      draft={selectionDraft}
      setDraft={setSelectionDraft}
      busy={busy}
      onClose={() => setSelectionOpen(false)}
      onRemove={removeFromToday}
      onSave={() => saveSelection([...selectedToday.map((priority) => priority.p_id), ...selectionDraft])}
    />}
  </>
}

function TodayPriorityRow({ priority, dailyData, onRemove, busy }) {
  const stats = todayStats(priority, dailyData)
  return <article className="today-priority-row">
    <div className="priority-title"><span className="rank">[{priority.rank}]</span><h2>{priority.name}</h2></div>
    <div className="today-row-stats"><span>Tasks: {stats.completed} / {stats.total}</span><span>{stats.percentage}% COMPLETE</span></div>
    <button className="danger-outline-button" type="button" onClick={() => onRemove(priority.p_id)} disabled={busy}>REMOVE FROM TODAY</button>
  </article>
}

function ManagePriorityRow({ priority, onEdit, onDelete, busy }) {
  return <article className="manage-row">
    <div className="manage-title"><span className="rank">[{priority.rank}]</span><h2>{priority.name}</h2></div>
    <div className="manage-actions"><button className="secondary-button small-button" type="button" onClick={onEdit} disabled={busy}>EDIT</button><button className="danger-outline-button small-button" type="button" onClick={onDelete} disabled={busy}>DELETE</button></div>
  </article>
}

function PriorityForm({ mode, priority, busy, onCancel, onSubmit }) {
  const [name, setName] = useState(priority?.name || '')
  const [rank, setRank] = useState(priority?.rank || '')
  const [error, setError] = useState('')

  function submit(event) {
    event.preventDefault()
    const cleanName = name.trim()
    const numericRank = Number(rank)
    if (!cleanName) return setError('NAME IS REQUIRED.')
    if (!Number.isInteger(numericRank) || numericRank < 1) return setError('RANK MUST BE A POSITIVE WHOLE NUMBER.')
    setError('')
    onSubmit(cleanName, numericRank)
  }

  return <form className="priority-form" onSubmit={submit}>
    <label>NAME<input value={name} onChange={(event) => setName(event.target.value)} maxLength="100" required autoFocus={mode === 'create'} /></label>
    <label>RANK<input value={rank} onChange={(event) => setRank(event.target.value)} type="number" min="1" step="1" required /></label>
    <div className="form-actions"><button className="primary-button small-button" type="submit" disabled={busy}>{mode === 'create' ? 'CREATE' : 'SAVE'}</button><button className="secondary-button small-button" type="button" onClick={onCancel} disabled={busy}>CANCEL</button></div>
    {error && <p className="error-message form-error">{error}</p>}
  </form>
}

function SelectionSheet({ available, selected, draft, setDraft, busy, onClose, onRemove, onSave }) {
  function toggle(priorityId) {
    setDraft((current) => current.includes(priorityId) ? current.filter((id) => id !== priorityId) : [...current, priorityId])
  }

  return <div className="task-overlay" role="dialog" aria-modal="true" aria-labelledby="selection-title">
    <div className="task-panel selection-panel">
      <div className="dialog-heading"><div><p className="eyebrow">DAILY CONFIGURATION</p><h2 id="selection-title">Add Today's Priorities</h2></div><button className="close-button" type="button" onClick={onClose} aria-label="Close">×</button></div>
      <p className="sheet-hint">SELECT ONE OR MORE PERMANENT PRIORITIES TO ADD.</p>
      <div className="selection-list">
        {!available.length && <div className="state-message">ALL PRIORITIES ARE ALREADY SELECTED.</div>}
        {available.map((priority) => <label className="selection-option" key={priority.p_id}><input type="checkbox" checked={draft.includes(priority.p_id)} onChange={() => toggle(priority.p_id)} /><span>[{priority.rank}] {priority.name}</span></label>)}
      </div>
      {selected.length > 0 && <div className="sheet-selected"><p className="eyebrow">CURRENTLY SELECTED</p>{selected.map((priority) => <div className="selected-chip" key={priority.p_id}><span>[{priority.rank}] {priority.name}</span><button type="button" onClick={() => onRemove(priority.p_id)} disabled={busy}>REMOVE</button></div>)}</div>}
      <div className="form-actions sheet-actions"><button className="primary-button" type="button" onClick={onSave} disabled={busy}>{busy ? 'SAVING...' : 'SAVE TODAY\'S PRIORITIES'}</button><button className="secondary-button" type="button" onClick={onClose} disabled={busy}>CANCEL</button></div>
    </div>
  </div>
}
