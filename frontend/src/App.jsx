import { useEffect, useState } from 'react'
import { getDailyPriorities, getPriorities, getToken, setToken } from './api.js'
import AppShell from './components/AppShell.jsx'
import AuthScreen from './components/AuthScreen.jsx'
import TodayDashboard from './components/TodayDashboard.jsx'
import BottomNavigation from './components/BottomNavigation.jsx'
import PlaceholderScreen from './components/PlaceholderScreen.jsx'
import PrioritiesScreen from './components/PrioritiesScreen.jsx'
import TasksScreen from './components/TasksScreen.jsx'
import StatsScreen from './components/StatsScreen.jsx'

const sections = {
  today: { title: "Today's Priorities", description: 'Daily priorities and progress.' },
  tasks: { title: 'Tasks', description: 'Task management will be added here.' },
  stats: { title: 'Stats', description: 'Performance history will be added here.' },
  priorities: { title: 'Priorities', description: 'Priority management will be added here.' },
}

function mergePriorities(daily, allPriorities) {
  const lifetime = new Map(allPriorities.map((priority) => [priority.p_id, priority.stats?.all_time?.equivalent_points ?? 0]))
  return (daily.priorities || []).map((priority) => ({
    ...priority,
    lifetimeEquivalent: lifetime.get(priority.p_id) ?? 0,
  }))
}

export default function App() {
  const [authenticated, setAuthenticated] = useState(Boolean(getToken()))
  const [section, setSection] = useState('today')
  const [dailyData, setDailyData] = useState(null)
  const [priorities, setPriorities] = useState([])
  const [allPriorities, setAllPriorities] = useState([])
  const [statsRefreshKey, setStatsRefreshKey] = useState(0)
  const [loading, setLoading] = useState(Boolean(getToken()))
  const [error, setError] = useState('')

  async function loadToday() {
    setLoading(true)
    setError('')
    try {
      const [daily, all] = await Promise.all([getDailyPriorities(), getPriorities()])
      setDailyData(daily)
      setAllPriorities(all)
      setPriorities(mergePriorities(daily, all))
    } catch (loadError) {
      if (/credentials|authorized|authentication/i.test(loadError.message)) {
        setToken(null)
        setAuthenticated(false)
      }
      setError(loadError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (authenticated) loadToday()
  }, [authenticated])

  function handleAuthenticated() {
    setAuthenticated(true)
    setSection('today')
  }

  function handleLogout() {
    setToken(null)
    setAuthenticated(false)
    setDailyData(null)
    setPriorities([])
    setAllPriorities([])
  }

  function handleSectionChange(nextSection) {
    setSection(nextSection)
    if (nextSection === 'stats') setStatsRefreshKey((key) => key + 1)
  }

  if (!authenticated) return <AuthScreen onAuthenticated={handleAuthenticated} />

  return (
    <AppShell onLogout={handleLogout}>
      <div className="content-wrap">
        {section === 'today' ? (
          <TodayDashboard
            data={dailyData}
            priorities={priorities}
            loading={loading}
            error={error}
            onRefresh={loadToday}
          />
        ) : section === 'tasks' ? (
          <TasksScreen
            allPriorities={allPriorities}
            loading={loading}
            error={error}
            onRefresh={loadToday}
          />
        ) : section === 'stats' ? (
          <StatsScreen key={statsRefreshKey} />
        ) : section === 'priorities' ? (
          <PrioritiesScreen
            allPriorities={allPriorities}
            dailyData={dailyData}
            loading={loading}
            error={error}
            onRefresh={loadToday}
          />
        ) : (
          <PlaceholderScreen {...sections[section]} />
        )}
      </div>
      <BottomNavigation activeSection={section} onChange={handleSectionChange} />
    </AppShell>
  )
}
