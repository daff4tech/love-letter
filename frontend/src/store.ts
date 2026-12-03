/** State global (Zustand): data API, koneksi SSE, dan aksi bersama. */

import { create } from 'zustand';

import { api, ApiError, getToken, setToken } from './api';
import { errorMessage } from './lib/format';
import type {
  AgentInfo,
  AgentRun,
  AppEvent,
  Health,
  Job,
  LogEntry,
  ModelEntry,
  ModelHealth,
  Project,
  ProjectDetail,
  Provider,
  WorkflowRun,
} from './types';

const EVENT_TYPES = [
  'stage.updated',
  'agent.started',
  'agent.log',
  'agent.finished',
  'asset.created',
  'asset.deleted',
  'job.created',
  'job.updated',
  'workflow.updated',
  'scene.updated',
  'project.updated',
  'character.updated',
];

const REFRESH_EVENTS = new Set([
  'stage.updated',
  'agent.started',
  'agent.finished',
  'asset.created',
  'asset.deleted',
  'scene.updated',
  'project.updated',
  'character.updated',
  'workflow.updated',
]);

export interface Toast {
  id: number;
  message: string;
  tone: 'info' | 'success' | 'error';
}

interface AppState {
  token: string | null;
  authEnabled: boolean;
  needsLogin: boolean;
  health: Health | null;
  models: ModelEntry[];
  modelHealth: Record<string, ModelHealth>;
  providers: Provider[];
  settings: Record<string, any>;
  projects: Project[];
  project: ProjectDetail | null;
  jobs: Job[];
  runs: AgentRun[];
  workflow: WorkflowRun | null;
  agents: AgentInfo[];
  events: AppEvent[];
  logs: LogEntry[];
  connected: boolean;
  loading: boolean;
  error: string | null;
  toast: Toast | null;

  bootstrap: () => Promise<void>;
  loadAll: () => Promise<void>;
  refreshCatalog: () => Promise<void>;
  refreshModelsHealth: () => Promise<void>;
  refreshProjects: () => Promise<void>;
  openProject: (id: string) => Promise<void>;
  closeProject: () => void;
  refreshCurrent: () => Promise<void>;
  refreshJobs: () => Promise<void>;
  setToken: (token: string | null) => void;
  logout: () => void;
  pushEvent: (event: AppEvent) => void;
  connect: () => void;
  disconnect: () => void;
  notify: (message: string, tone?: Toast['tone']) => void;
  clearError: () => void;
  guard: <T>(action: () => Promise<T>, success?: string) => Promise<T | undefined>;
}

let source: EventSource | null = null;
let refreshTimer: ReturnType<typeof setTimeout> | null = null;

function scheduleRefresh(fn: () => void, delay = 300): void {
  if (refreshTimer) clearTimeout(refreshTimer);
  refreshTimer = setTimeout(() => {
    refreshTimer = null;
    fn();
  }, delay);
}

export const useApp = create<AppState>((set, get) => ({
  token: getToken(),
  authEnabled: false,
  needsLogin: false,
  health: null,
  models: [],
  modelHealth: {},
  providers: [],
  settings: {},
  projects: [],
  project: null,
  jobs: [],
  runs: [],
  workflow: null,
  agents: [],
  events: [],
  logs: [],
  connected: false,
  loading: false,
  error: null,
  toast: null,

  bootstrap: async () => {
    set({ loading: true, error: null });
    try {
      const auth = await api.authStatus();
      const needsLogin = auth.enabled && !auth.authenticated;
      set({ authEnabled: auth.enabled, needsLogin });
      if (!needsLogin) {
        await get().loadAll();
        get().connect();
      }
    } catch (error) {
      set({ error: errorMessage(error) });
    } finally {
      set({ loading: false });
    }
  },

  loadAll: async () => {
    const [health, models, providers, settings, projects, agents, jobs] = await Promise.all([
      api.health(),
      api.models(),
      api.providers(),
      api.settings(),
      api.projects(),
      api.agents(),
      api.jobs(),
    ]);
    set({
      health,
      models: models.models,
      providers,
      settings: settings.values,
      projects,
      agents: agents.agents,
      jobs,
    });
  },

  refreshCatalog: async () => {
    const [models, providers, settings] = await Promise.all([api.models(), api.providers(), api.settings()]);
    set({ models: models.models, providers, settings: settings.values });
  },

  refreshModelsHealth: async () => {
    const result = await api.modelsHealth();
    const map: Record<string, ModelHealth> = {};
    for (const item of result.models) map[item.key] = item;
    set({ modelHealth: map });
  },

  refreshProjects: async () => {
    set({ projects: await api.projects() });
  },

  openProject: async (id) => {
    set({ loading: true, error: null });
    try {
      const [detail, workflow, runs, jobs] = await Promise.all([
        api.project(id),
        api.workflow(id),
        api.agentRuns(id),
        api.jobs(id),
      ]);
      // Jangan pernah menyimpan bentuk yang tidak dikenal: halaman proyek akan crash.
      if (!detail?.project?.id) throw new Error('Respons proyek dari server tidak valid.');
      set({
        project: detail,
        workflow: workflow.workflow,
        runs,
        jobs,
        logs: get().logs.filter((log) => log.project_id === id).slice(-200),
      });
    } catch (error) {
      set({ error: errorMessage(error) });
    } finally {
      set({ loading: false });
    }
  },

  closeProject: () => set({ project: null, workflow: null, runs: [], logs: [] }),

  refreshCurrent: async () => {
    const current = get().project;
    if (!current) return;
    try {
      const [detail, workflow, runs, jobs] = await Promise.all([
        api.project(current.project.id),
        api.workflow(current.project.id),
        api.agentRuns(current.project.id),
        api.jobs(current.project.id),
      ]);
      if (!detail?.project?.id) return;
      set({ project: detail, workflow: workflow.workflow, runs, jobs });
    } catch {
      /* proyek mungkin sudah dihapus */
    }
  },

  refreshJobs: async () => {
    const current = get().project;
    set({ jobs: await api.jobs(current?.project.id) });
  },

  setToken: (token) => {
    setToken(token);
    set({ token, needsLogin: !token });
  },

  logout: () => {
    setToken(null);
    get().disconnect();
    set({ token: null, needsLogin: true, project: null, events: [], logs: [] });
  },

  pushEvent: (event) => {
    const state = get();
    set({ events: [...state.events.slice(-299), event] });
    const currentId = state.project?.project.id ?? null;
    const mine = !event.project_id || event.project_id === currentId;

    if (event.type === 'agent.log' && mine) {
      const entry: LogEntry = {
        id: `${event.id}`,
        ts: event.ts,
        project_id: event.project_id,
        agent: event.agent ?? '',
        agent_name: event.agent_name ?? '',
        stage: event.stage ?? '',
        level: event.level ?? 'info',
        message: event.message ?? '',
      };
      set({ logs: [...state.logs.slice(-399), entry] });
    }
    if (REFRESH_EVENTS.has(event.type) && mine) {
      scheduleRefresh(() => void get().refreshCurrent());
    }
    if (event.type === 'job.updated' || event.type === 'job.created') {
      scheduleRefresh(() => void get().refreshJobs(), 500);
    }
    if (event.type === 'workflow.updated' || event.type === 'job.updated') {
      scheduleRefresh(() => void get().refreshProjects(), 800);
    }
  },

  connect: () => {
    if (source) return;
    const token = getToken();
    const url = `/api/events${token ? `?token=${encodeURIComponent(token)}` : ''}`;
    const es = new EventSource(url);
    source = es;
    es.onopen = () => set({ connected: true });
    es.onerror = () => set({ connected: false });
    for (const type of EVENT_TYPES) {
      es.addEventListener(type, (raw) => {
        try {
          const event = JSON.parse((raw as MessageEvent).data) as AppEvent;
          get().pushEvent(event);
        } catch {
          /* abaikan event yang tidak bisa dibaca */
        }
      });
    }
  },

  disconnect: () => {
    if (source) {
      source.close();
      source = null;
    }
    set({ connected: false });
  },

  notify: (message, tone = 'info') => {
    const id = Date.now();
    set({ toast: { id, message, tone } });
    setTimeout(() => {
      if (get().toast?.id === id) set({ toast: null });
    }, 4500);
  },

  clearError: () => set({ error: null }),

  guard: async (action, success) => {
    try {
      const result = await action();
      if (success) get().notify(success, 'success');
      return result;
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        set({ needsLogin: true });
      } else {
        get().notify(errorMessage(error), 'error');
      }
      return undefined;
    }
  },
}));
