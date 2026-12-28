export default function PriorityItem({ priority, onViewTasks }) {
  const total = priority.tasks_assigned || 0
  const completed = priority.tasks_completed || 0
  const percentage = total ? Math.round((completed / total) * 100) : 0

  return <article className="priority-card">
    <div className="priority-header"><div className="priority-title"><span className="rank">[{priority.rank}]</span><h2>{priority.name}</h2></div><span className="active-tag">ACTIVE</span></div>
    <div className="progress-row"><span>Tasks: {completed} / {total}</span><div className="progress-track" role="progressbar" aria-valuenow={percentage} aria-valuemin="0" aria-valuemax="100" aria-label={`${priority.name} completion`}><div className="progress-fill" style={{ width: `${percentage}%` }} /></div><span>{percentage}%</span></div>
    <div className="points-row"><span>All-time: <b>{priority.lifetimeEquivalent}</b></span><span>Today: <b>+{priority.completed_equivalent || 0}</b></span></div>
    <button className="pending-button" type="button" onClick={() => onViewTasks(priority)}>[ View Pending Tasks &nbsp;› ]</button>
  </article>
}
