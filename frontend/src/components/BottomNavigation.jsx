const items = [
  ['today', '▣', 'Today'],
  ['tasks', '▱', 'Tasks'],
  ['stats', '▥', 'Stats'],
  ['priorities', '⚙', 'Priorities'],
]

export default function BottomNavigation({ activeSection, onChange }) {
  return <nav className="bottom-nav" aria-label="Primary navigation">
    {items.map(([id, icon, label]) => <button key={id} className={activeSection === id ? 'nav-item active' : 'nav-item'} type="button" onClick={() => onChange(id)}><span className="nav-icon" aria-hidden="true">{icon}</span><span>{label}</span></button>)}
  </nav>
}
