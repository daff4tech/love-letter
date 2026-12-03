/** Tata letak utama: sidebar, bilah atas, konten, toast, dan layar login. */

import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  BookOpen,
  Boxes,
  Film,
  FolderKanban,
  Image as ImageIcon,
  KeyRound,
  LayoutDashboard,
  LayoutGrid,
  LogOut,
  Mic,
  Scissors,
  Settings as SettingsIcon,
  Users,
  Workflow,
} from 'lucide-react';

import { api } from '../api';
import { cn, errorMessage } from '../lib/format';
import { useApp } from '../store';
import { Badge, Button, Dot, Field, Input, Spinner } from './ui';

const STUDIO_ITEMS = [
  { page: 'story', label: 'Story Studio', icon: BookOpen },
  { page: 'characters', label: 'Character Studio', icon: Users },
  { page: 'storyboard', label: 'Storyboard Studio', icon: LayoutGrid },
  { page: 'images', label: 'Image Studio', icon: ImageIcon },
  { page: 'animation', label: 'Animation Studio', icon: Film },
  { page: 'audio', label: 'Audio Studio', icon: Mic },
  { page: 'editor', label: 'Video Editor', icon: Scissors },
  { page: 'agents', label: 'AI Agents', icon: Workflow },
];

const SYSTEM_ITEMS = [
  { to: '/models', label: 'Model Library', icon: Boxes },
  { to: '/api-manager', label: 'API Manager', icon: KeyRound },
  { to: '/settings', label: 'Settings', icon: SettingsIcon },
];

function LoginScreen() {
  const { setToken, bootstrap } = useApp();
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const result = await api.login(username, password);
      setToken(result.token);
      await bootstrap();
    } catch (loginError) {
      setError(errorMessage(loginError));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex h-full items-center justify-center bg-slate-950 p-4">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-6">
        <div>
          <h1 className="text-lg font-semibold text-slate-100">D4-AI Studio</h1>
          <p className="text-xs text-slate-400">Masuk untuk melanjutkan.</p>
        </div>
        <Field label="Username">
          <Input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" />
        </Field>
        <Field label="Password">
          <Input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
          />
        </Field>
        {error && <p className="text-xs text-red-400">{error}</p>}
        <Button type="submit" loading={busy} className="w-full">
          Masuk
        </Button>
      </form>
    </div>
  );
}

export function Layout() {
  const location = useLocation();
  const {
    bootstrap,
    loading,
    needsLogin,
    health,
    connected,
    project,
    toast,
    error,
    clearError,
    authEnabled,
    logout,
  } = useApp();

  useEffect(() => {
    void bootstrap();
  }, []);

  if (needsLogin) return <LoginScreen />;
  if (loading && !health) {
    return (
      <div className="flex h-full items-center justify-center">
        <Spinner label="Menyiapkan D4-AI Studio…" />
      </div>
    );
  }

  const projectId = project?.project.id;
  const sidebarLink = 'flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-slate-400 transition hover:bg-slate-800/70 hover:text-slate-100';
  const activeLink = 'bg-indigo-600/15 text-indigo-300';

  return (
    <div className="flex h-full">
      <aside className="flex w-60 shrink-0 flex-col border-r border-slate-800 bg-slate-950">
        <div className="flex items-center gap-2 border-b border-slate-800 px-4 py-3.5">
          <span className="text-lg">🎬</span>
          <div>
            <p className="text-sm font-semibold text-slate-100">D4-AI Studio</p>
            <p className="text-[11px] text-slate-500">v{health?.version ?? '0.1.0'}</p>
          </div>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          <div className="space-y-1">
            <p className="px-3 text-[11px] font-semibold tracking-wider text-slate-600 uppercase">Utama</p>
            <NavLink to="/" end className={({ isActive }) => cn(sidebarLink, isActive && activeLink)}>
              <LayoutDashboard className="h-4 w-4" />
              Dashboard
            </NavLink>
            <NavLink to="/projects" className={({ isActive }) => cn(sidebarLink, isActive && activeLink)}>
              <FolderKanban className="h-4 w-4" />
              My Projects
            </NavLink>
          </div>

          <div className="space-y-1">
            <p className="px-3 text-[11px] font-semibold tracking-wider text-slate-600 uppercase">Studio</p>
            {projectId ? (
              STUDIO_ITEMS.map(({ page, label, icon: Icon }) => (
                <NavLink
                  key={page}
                  to={`/p/${projectId}/${page}`}
                  className={({ isActive }) => cn(sidebarLink, isActive && activeLink)}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </NavLink>
              ))
            ) : (
              <p className="px-3 py-2 text-xs text-slate-600">Pilih proyek untuk membuka studio.</p>
            )}
          </div>

          <div className="space-y-1">
            <p className="px-3 text-[11px] font-semibold tracking-wider text-slate-600 uppercase">Sistem</p>
            {SYSTEM_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} className={({ isActive }) => cn(sidebarLink, isActive && activeLink)}>
                <Icon className="h-4 w-4" />
                {label}
              </NavLink>
            ))}
          </div>
        </nav>

        <div className="space-y-2 border-t border-slate-800 p-3">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Dot tone={connected ? 'emerald' : 'slate'} />
            {connected ? 'Event real-time aktif' : 'Event terputus'}
          </div>
          {authEnabled && (
            <Button variant="ghost" size="sm" icon={<LogOut className="h-3.5 w-3.5" />} onClick={logout} className="w-full justify-start">
              Keluar
            </Button>
          )}
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between gap-3 border-b border-slate-800 bg-slate-950/60 px-6 py-3">
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-slate-200">
              {project ? project.project.name : 'D4-AI Studio'}
            </p>
            {project && <p className="truncate text-xs text-slate-500">{project.project.idea || 'Belum ada ide'}</p>}
          </div>
          <div className="flex shrink-0 items-center gap-2">
            <Badge tone={health?.worker.running ? 'emerald' : 'red'}>
              <Dot tone={health?.worker.running ? 'emerald' : 'red'} />
              Worker
            </Badge>
            <Badge tone="indigo">Mode {health?.mode ?? 'local'}</Badge>
            <Badge tone={health?.database.ok ? 'emerald' : 'red'}>DB</Badge>
          </div>
        </header>

        {error && (
          <div className="flex items-center justify-between border-b border-red-500/30 bg-red-500/10 px-6 py-2 text-xs text-red-300">
            <span>{error}</span>
            <button onClick={clearError} className="underline">
              Tutup
            </button>
          </div>
        )}

        <main key={location.pathname} className="min-h-0 flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>

      {toast && (
        <div
          className={cn(
            'fixed right-5 bottom-5 z-50 max-w-sm rounded-lg border px-4 py-3 text-sm shadow-xl',
            toast.tone === 'error' && 'border-red-500/40 bg-red-950 text-red-200',
            toast.tone === 'success' && 'border-emerald-500/40 bg-emerald-950 text-emerald-200',
            toast.tone === 'info' && 'border-slate-700 bg-slate-900 text-slate-200',
          )}
        >
          {toast.message}
        </div>
      )}
    </div>
  );
}
