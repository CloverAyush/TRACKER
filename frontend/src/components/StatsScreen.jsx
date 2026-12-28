import { useEffect, useMemo, useState } from 'react'
import { getStatsOverview } from '../api.js'

const difficulties = [
  ['hard', 50],
  ['medium', 30],
  ['easy', 15],
]

export default function StatsScreen() {
  const [overview, setOverview] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadOverview() {
    setLoading(true)
    setError('')
    try {
      setOverview(await getStatsOverview())
    } catch (loadError) {
      setError(loadError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadOverview()
  }, [])

  if (loading) return <div className="state-message">SYNCING STATISTICS...</div>
  if (error) return <div className="state-message error-message">{error}<button className="secondary-button stats-retry" type="button" onClick={loadOverview}>RETRY</button></div>
  if (!overview) return null

  const hasData = overview.all_time.total_tasks > 0 || overview.priorities.length > 0
  if (!hasData) return <EmptyStats />

  return <section className="stats-screen" aria-label="Statistics">
    <div className="section-heading"><span aria-hidden="true">›</span><h1>Statistics</h1><i /></div>
    <OverviewSection data={overview.all_time} />
    <TodaySection data={overview.today} />
    <InvestmentSection data={overview.invested_priorities} />
    <PriorityOutputSection priorities={overview.priorities} evaluation={overview.long_term_evaluation} />
    <DifficultySection data={overview.all_time.difficulty} />
  </section>
}

function EmptyStats() {
  return <section className="stats-screen"><div className="section-heading"><span aria-hidden="true">›</span><h1>Statistics</h1><i /></div><div className="state-message">NO STATISTICS YET.<br />CREATE TASKS TO START TRACKING OUTPUT.</div></section>
}

function Metric({ label, value, className = '' }) {
  return <div className={`stats-metric ${className}`}><strong>{value}</strong><span>{label}</span></div>
}

function StatsSection({ title, children }) {
  return <section className="stats-section"><div className="stats-section-heading"><span>›</span><h2>{title}</h2><i /></div>{children}</section>
}

function OverviewSection({ data }) {
  return <StatsSection title="ALL-TIME OVERVIEW">
    <div className="metrics-grid overview-grid">
      <Metric label="COMPLETED TASKS" value={data.completed_tasks} />
      <Metric label="TOTAL TASKS" value={data.total_tasks} />
      <Metric label="COMPLETION" value={`${data.completion_percentage}%`} />
      <Metric label="MISSED / OVERDUE" value={data.missed_tasks} className="warning-metric" />
      <Metric label="TOTAL EQUIVALENT" value={data.equivalent_points} className="wide-metric" />
    </div>
  </StatsSection>
}

function TodaySection({ data }) {
  return <StatsSection title="TODAY'S PERFORMANCE">
    <div className="metrics-grid today-grid">
      <Metric label="COMPLETED" value={data.completed_tasks} />
      <Metric label="PENDING" value={data.pending_tasks} />
      <Metric label="TOTAL TASKS" value={data.total_tasks} />
      <Metric label="WEIGHTED COMPLETED" value={data.weighted_completed} />
      <Metric label="WEIGHTED PLANNED" value={data.weighted_planned} />
      <Metric label="WEIGHTED COMPLETION" value={`${Math.round(data.weighted_completion_percentage)}%`} />
    </div>
  </StatsSection>
}

function InvestmentSection({ data }) {
  return <StatsSection title="INVESTMENT RANGE">
    <div className="investment-grid">
      <InvestmentCard label="HIGHEST INVESTED" priority={data.highest} />
      <InvestmentCard label="LOWEST INVESTED" priority={data.lowest} />
    </div>
  </StatsSection>
}

function InvestmentCard({ label, priority }) {
  if (!priority) return <div className="investment-card empty-investment"><span>{label}</span><b>NO PRIORITIES</b></div>
  return <div className="investment-card"><span>{label}</span><strong>{priority.name}</strong><small>[{priority.rank}] / {priority.equivalent_points} EQ</small></div>
}

function PriorityOutputSection({ priorities, evaluation }) {
  const maxOutput = Math.max(0, ...priorities.map((priority) => priority.equivalent_points))
  const inversions = evaluation?.inversions || []
  const inversionIds = useMemo(() => new Set(inversions.flatMap((item) => [item.higher_ranked.p_id, item.lower_ranked.p_id])), [inversions])

  return <StatsSection title="OUTPUT BY PRIORITY">
    {!priorities.length ? <div className="state-message">NO PRIORITIES.</div> : <div className="priority-output-list">{priorities.map((priority) => {
      const width = maxOutput ? Math.round((priority.equivalent_points / maxOutput) * 100) : 0
      return <div className="priority-output-row" key={priority.p_id}>
        <div className="priority-output-heading"><span className="rank">[{priority.rank}]</span><strong>{priority.name}</strong><span>{priority.equivalent_points} EQ / {priority.completed_tasks} TASKS</span></div>
        <div className="output-track"><div style={{ width: `${width}%` }} /></div>
        {inversionIds.has(priority.p_id) && <small className="inversion-label">RANK-ORDER INVERSION</small>}
      </div>
    })}</div>}
  </StatsSection>
}

function DifficultySection({ data }) {
  return <StatsSection title="DIFFICULTY DISTRIBUTION">
    <div className="difficulty-list">{difficulties.map(([difficulty, weight]) => {
      const item = data[difficulty] || { completed_tasks: 0, equivalent_points: 0 }
      return <div className="difficulty-row" key={difficulty}><span className="difficulty-name">{difficulty.toUpperCase()}</span><span>{item.completed_tasks} TASKS</span><b>{item.equivalent_points} EQ</b><small>× {weight}</small></div>
    })}</div>
  </StatsSection>
}
