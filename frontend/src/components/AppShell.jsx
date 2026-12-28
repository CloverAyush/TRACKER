export default function AppShell({ children, onLogout }) {
  const date = new Intl.DateTimeFormat(undefined, { weekday: 'short', month: 'short', day: 'numeric' }).format(new Date())

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">[ <span>TRACKER</span> ]</div>
        <time dateTime={new Date().toISOString().slice(0, 10)}>{date}</time>
      </header>
      {children}
      <button className="logout-button" type="button" onClick={onLogout}>LOG OUT</button>
    </main>
  )
}
