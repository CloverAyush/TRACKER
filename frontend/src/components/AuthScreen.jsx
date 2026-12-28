import { useState } from 'react'
import { login, register } from '../api.js'

export default function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      if (mode === 'register') {
        await register(username, password)
        setMessage('ACCOUNT CREATED. AUTHENTICATE TO CONTINUE.')
        setMode('login')
      } else {
        await login(username, password)
        onAuthenticated()
      }
    } catch (submitError) {
      setError(submitError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="auth-screen">
      <div className="auth-mark">[ <span>TRACKER</span> ]</div>
      <p className="eyebrow">PERSONAL TASK SYSTEM</p>
      <form className="auth-form" onSubmit={submit}>
        <label>USERNAME<input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" required /></label>
        <label>PASSWORD<input value={password} onChange={(event) => setPassword(event.target.value)} type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required /></label>
        <button className="primary-button" type="submit" disabled={busy}>{busy ? '[ CONNECTING... ]' : `[ ${mode === 'login' ? 'AUTHENTICATE' : 'CREATE ACCOUNT'} ]`}</button>
      </form>
      {error && <p className="error-message" role="alert">{error}</p>}
      {message && <p className="success-message">{message}</p>}
      <button className="text-button" type="button" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(''); setMessage('') }}>
        {mode === 'login' ? 'Need an account? REGISTER' : 'Already registered? AUTHENTICATE'}
      </button>
    </main>
  )
}
