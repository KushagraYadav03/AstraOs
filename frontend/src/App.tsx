import React, { useEffect, useState } from 'react'
import {
  Activity, Bot, Brain, CheckCircle2, Cloud, Cpu, Database, Flame,
  KeyRound, LayoutDashboard, LogIn, Network, ShieldAlert, Sparkles, X,
} from 'lucide-react'
import { api, getToken, setToken } from './lib/api'
import { InferencePage, MemoryPage, ModelStudioPage, OverviewPage, RAGPage, TrainingLabPage } from './pages/PagesAI'
import { AgentsPage, ApiMgmtPage, CloudPage, EvaluationPage, IAMPage, ObservabilityPage, SecurityPage } from './pages/PagesOps'

const NAV_GROUPS = [
  {
    label: 'Command Center',
    items: [{ id: 'overview', label: 'Enterprise Overview', icon: LayoutDashboard }],
  },
  {
    label: 'AI & Knowledge',
    items: [
      { id: 'models', label: 'AI Model Studio', icon: Cpu },
      { id: 'training', label: 'Training & Fine-Tuning', icon: Flame },
      { id: 'inference', label: 'Inference Engine', icon: Sparkles },
      { id: 'memory', label: 'Context & AI Memory', icon: Brain },
      { id: 'rag', label: 'Enterprise RAG', icon: Database },
    ],
  },
  {
    label: 'Agents & APIs',
    items: [
      { id: 'agents', label: 'Agent Studio (MCP/A2A)', icon: Bot },
      { id: 'apis', label: 'API Management', icon: Network },
    ],
  },
  {
    label: 'Cloud & Reliability',
    items: [
      { id: 'cloud', label: 'Cloud & Distributed', icon: Cloud },
      { id: 'observability', label: 'Observability Center', icon: Activity },
      { id: 'evaluation', label: 'AI Evaluation', icon: CheckCircle2 },
    ],
  },
  {
    label: 'Security & Access',
    items: [
      { id: 'security', label: 'Cybersecurity Center', icon: ShieldAlert },
      { id: 'iam', label: 'IAM & RBAC', icon: KeyRound },
    ],
  },
]

const TITLES: Record<string, string> = NAV_GROUPS.flatMap((g) => g.items).reduce(
  (acc, item) => ({ ...acc, [item.id]: item.label }),
  {},
)

export default function App() {
  const [active, setActive] = useState('overview')
  const [user, setUser] = useState<any>(null)
  const [showLogin, setShowLogin] = useState(false)
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('AstraAdmin@2026!')
  const [loginErr, setLoginErr] = useState('')

  useEffect(() => {
    if (getToken()) {
      api('/api/v1/iam/me').then(setUser).catch(() => setToken(null))
    }
  }, [])

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoginErr('')
    try {
      const res = await api('/api/v1/iam/login', { method: 'POST', body: JSON.stringify({ username, password }) })
      setToken(res.access_token)
      setUser(res.user)
      setShowLogin(false)
    } catch (err: any) {
      setLoginErr(err.message)
    }
  }

  const renderPage = () => {
    switch (active) {
      case 'models': return <ModelStudioPage />
      case 'training': return <TrainingLabPage />
      case 'inference': return <InferencePage />
      case 'memory': return <MemoryPage />
      case 'rag': return <RAGPage />
      case 'agents': return <AgentsPage />
      case 'apis': return <ApiMgmtPage />
      case 'cloud': return <CloudPage />
      case 'observability': return <ObservabilityPage />
      case 'evaluation': return <EvaluationPage />
      case 'security': return <SecurityPage />
      case 'iam': return <IAMPage user={user} onLogout={() => setUser(null)} />
      default: return <OverviewPage onNavigate={setActive} />
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">A</div>
          <div>
            <div className="brand-title">AstraOS</div>
            <div className="brand-sub">Enterprise AI OS</div>
          </div>
        </div>
        {NAV_GROUPS.map((group) => (
          <div key={group.label} className="nav-group">
            <div className="nav-group-label">{group.label}</div>
            {group.items.map((item) => {
              const Icon = item.icon
              return (
                <button
                  key={item.id}
                  className={`nav-item ${active === item.id ? 'active' : ''}`}
                  onClick={() => setActive(item.id)}
                >
                  <Icon size={16} />
                  <span>{item.label}</span>
                </button>
              )
            })}
          </div>
        ))}
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">
            <span>{TITLES[active]}</span>
            <span className="badge badge-green">Local Engine Active</span>
          </div>
          <div className="topbar-right">
            {user ? (
              <span className="badge badge-cyan">{user.username} ({user.role})</span>
            ) : (
              <button className="btn btn-sm btn-primary" onClick={() => setShowLogin(true)}>
                <LogIn size={14} /> Sign In (JWT)
              </button>
            )}
          </div>
        </header>
        <main className="content">{renderPage()}</main>
      </div>

      {showLogin && (
        <div className="modal-backdrop">
          <form className="modal" onSubmit={handleLogin}>
            <div className="row" style={{ justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ margin: 0 }}>Sign In to AstraOS IAM</h3>
              <button type="button" className="btn btn-sm" onClick={() => setShowLogin(false)}><X size={14} /></button>
            </div>
            {loginErr && <div className="alert">{loginErr}</div>}
            <div className="field"><label>Username</label><input className="input" value={username} onChange={(e) => setUsername(e.target.value)} /></div>
            <div className="field"><label>Password</label><input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
            <div className="muted mb-3" style={{ fontSize: 11.5 }}>
              Dev demo accounts: <span className="mono">admin</span>, <span className="mono">developer</span>, <span className="mono">viewer</span>
            </div>
            <button type="submit" className="btn btn-primary" style={{ width: '100%', justifyContent: 'center' }}>Authenticate &amp; Issue JWT</button>
          </form>
        </div>
      )}
    </div>
  )
}
