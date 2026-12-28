import { useMemo, useState } from 'react'
import { completeTask, getTasks } from '../api.js'
import PriorityItem from './PriorityItem.jsx'

function Summary({ data }) {
  const summary = useMemo(() => {
    const items = data?.priorities || []
    const completed = items.reduce((total, item) => total + item.tasks_completed, 0)
    const tasks = items.reduce((total, item) => total + item.tasks_assigned, 0)
    const points = items.reduce((total, item) => total + (item.completed_equivalent || 0), 0)
    return { completed, tasks, points, percentage: tasks ? Math.round((completed / tasks) * 100) : 0 }
  }, [data])

  return <section className="summary" aria-label="Today's summary">
    <div><strong>{summary.completed} / {summary.tasks}</strong><span>TASKS COMPLETED</span></div>
    <div><strong>{summary.points}</strong><span>TODAY EQUIVALENT</span></div>
    <div><strong>{summary.percentage}%</strong><span>COMPLETION</span></div>
  </section>
}

export default function TodayDashboard({ data, priorities, loading, error, onRefresh }) {
  const [selected, setSelected] = useState(null)
  const [pending, setPending] = useState([])
  const [taskLoading, setTaskLoading] = useState(false)
  const [taskError, setTaskError] = useState('')

  async function openTasks(priority) {
    setSelected(priority)
    setPending([])
    setTaskError('')
    setTaskLoading(true)
    try {
      const tasks = await getTasks(priority.p_id)
      setPending(tasks.filter((task) => !task.is_completed))
    } catch (loadError) {
      setTaskError(loadError.message)
    } finally {
      setTaskLoading(false)
    }
  }

  async function finishTask(taskId) {
    try {
      await completeTask(taskId)
      await openTasks(selected)
      await onRefresh()
    } catch (completeError) {
      setTaskError(completeError.message)
    }
  }

  if (loading && !data) return <div className="state-message">SYNCING TODAY...</div>
  if (error && !data) return <div className="state-message error-message">{error}<button className="secondary-button" type="button" onClick={onRefresh}>RETRY</button></div>

  return <>
    <Summary data={data} />
    <div className="section-heading"><span aria-hidden="true">›</span><h1>Today's Priorities</h1><i /></div>
    {error && <div className="inline-error error-message">{error}</div>}
    <section className="priorities-list">
      {!priorities.length && <div className="state-message">NO PRIORITIES SELECTED FOR TODAY.</div>}
      {priorities.map((priority) => <PriorityItem key={priority.p_id} priority={priority} onViewTasks={openTasks} />)}
    </section>
    {selected && <TaskList priority={selected} tasks={pending} loading={taskLoading} error={taskError} onClose={() => setSelected(null)} onComplete={finishTask} />}
  </>
}

function TaskList({ priority, tasks, loading, error, onClose, onComplete }) {
  return <div className="task-overlay" role="dialog" aria-modal="true" aria-labelledby="pending-title">
    <div className="task-panel">
      <div className="dialog-heading"><div><p className="eyebrow">PENDING TASKS</p><h2 id="pending-title">{priority.name}</h2></div><button className="close-button" type="button" onClick={onClose} aria-label="Close">×</button></div>
      {loading && <div className="state-message">LOADING TASKS...</div>}
      {!loading && error && <div className="state-message error-message">{error}</div>}
      {!loading && !error && !tasks.length && <div className="state-message">NO PENDING TASKS.<br />PRIORITY COMPLETE.</div>}
      {!loading && !error && tasks.length > 0 && <div className="task-list">{tasks.map((task) => <div className="task-row" key={task.id}><span>{task.title}<small>{task.difficulty.toUpperCase()}</small></span><button className="complete-button" type="button" onClick={() => onComplete(task.id)}>COMPLETE</button></div>)}</div>}
    </div>
  </div>
}
