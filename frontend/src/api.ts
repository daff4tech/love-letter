/** Klien HTTP untuk API backend. */

import type {
  AgentInfo,
  AgentLog,
  AgentRun,
  Asset,
  Character,
  Health,
  Job,
  ModelEntry,
  ModelHealth,
  Project,
  ProjectDetail,
  Provider,
  Scene,
  SceneSpec,
  Stage,
  StageKey,
  StageVersion,
  WorkflowRun,
} from './types';

const TOKEN_KEY = 'd4ai_token';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const token = getToken();
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const response = await fetch(path, { ...init, headers });
  if (!response.ok) {
    let detail: unknown = response.statusText;
    try {
      const body = await response.json();
      detail = body?.detail ?? body;
    } catch {
      /* respons bukan JSON */
    }
    const message = typeof detail === 'string' ? detail : JSON.stringify(detail);
    throw new ApiError(response.status, message);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

const json = (body: unknown): string => JSON.stringify(body);

export const api = {
  // --- kesehatan & autentikasi ---------------------------------------------
  health: () => request<Health>('/api/health'),
  modelsHealth: () => request<{ models: ModelHealth[] }>('/api/health/models'),
  modelHealth: (key: string) => request<ModelHealth>(`/api/health/models/${encodeURIComponent(key)}`),
  authStatus: () => request<{ enabled: boolean; authenticated: boolean }>('/api/auth/status'),
  login: (username: string, password: string) =>
    request<{ token: string; expires_in: number }>('/api/auth/login', {
      method: 'POST',
      body: json({ username, password }),
    }),
  setupAuth: (username: string, password: string) =>
    request<{ token: string }>('/api/auth/setup', { method: 'POST', body: json({ username, password }) }),
  disableAuth: () => request<{ enabled: boolean }>('/api/auth/disable', { method: 'POST' }),

  // --- proyek ---------------------------------------------------------------
  projects: () => request<Project[]>('/api/projects'),
  createProject: (body: {
    name: string;
    idea?: string;
    description?: string;
    language?: string;
    mode?: string;
    settings?: Record<string, unknown>;
  }) => request<Project>('/api/projects', { method: 'POST', body: json(body) }),
  project: (id: string) => request<ProjectDetail>(`/api/projects/${id}`),
  updateProject: (id: string, body: Record<string, unknown>) =>
    request<Project>(`/api/projects/${id}`, { method: 'PATCH', body: json(body) }),
  deleteProject: (id: string) => request<{ deleted: string }>(`/api/projects/${id}`, { method: 'DELETE' }),

  // --- tahap ----------------------------------------------------------------
  stages: (id: string) => request<Stage[]>(`/api/projects/${id}/stages`),
  updateStageData: (id: string, key: StageKey, data: Record<string, unknown>, note = 'Edit manual') =>
    request<Stage>(`/api/projects/${id}/stages/${key}/data`, { method: 'PUT', body: json({ data, note }) }),
  stageVersions: (id: string, key: StageKey) =>
    request<StageVersion[]>(`/api/projects/${id}/stages/${key}/versions`),
  restoreStage: (id: string, key: StageKey, version: number) =>
    request<Stage>(`/api/projects/${id}/stages/${key}/versions/${version}/restore`, { method: 'POST' }),
  runStage: (id: string, key: StageKey, options: Record<string, unknown> = {}) =>
    request<{ job_id: string; status: string }>(`/api/projects/${id}/stages/${key}/run`, {
      method: 'POST',
      body: json(options),
    }),

  // --- scene ----------------------------------------------------------------
  scenes: (id: string) => request<Scene[]>(`/api/projects/${id}/scenes`),
  createScene: (id: string, spec: Partial<SceneSpec>, afterSceneId?: string) =>
    request<Scene>(`/api/projects/${id}/scenes`, {
      method: 'POST',
      body: json({ spec, after_scene_id: afterSceneId ?? null }),
    }),
  updateScene: (id: string, sceneId: string, spec: Partial<SceneSpec>) =>
    request<Scene>(`/api/projects/${id}/scenes/${sceneId}`, { method: 'PATCH', body: json({ spec }) }),
  deleteScene: (id: string, sceneId: string) =>
    request<{ deleted: string }>(`/api/projects/${id}/scenes/${sceneId}`, { method: 'DELETE' }),
  reorderScenes: (id: string, sceneIds: string[]) =>
    request<Scene[]>(`/api/projects/${id}/scenes/reorder`, { method: 'POST', body: json({ scene_ids: sceneIds }) }),
  regenerate: (id: string, sceneId: string, body: Record<string, unknown>) =>
    request<{ job_id: string; status: string }>(`/api/projects/${id}/scenes/${sceneId}/regenerate`, {
      method: 'POST',
      body: json(body),
    }),

  // --- karakter & aset ------------------------------------------------------
  characters: (id: string) => request<Character[]>(`/api/projects/${id}/characters`),
  updateCharacter: (id: string, characterId: string, spec: Record<string, unknown>) =>
    request<Character>(`/api/projects/${id}/characters/${characterId}`, { method: 'PATCH', body: json({ spec }) }),
  deleteCharacter: (id: string, characterId: string) =>
    request<{ deleted: string }>(`/api/projects/${id}/characters/${characterId}`, { method: 'DELETE' }),
  assets: (id: string, kind?: string) =>
    request<Asset[]>(`/api/projects/${id}/assets${kind ? `?kind=${encodeURIComponent(kind)}` : ''}`),
  deleteAsset: (assetId: string) => request<{ deleted: string }>(`/api/assets/${assetId}`, { method: 'DELETE' }),

  // --- workflow, job, agent -------------------------------------------------
  startWorkflow: (id: string, body: Record<string, unknown>) =>
    request<{ workflow: WorkflowRun; job: Job }>(`/api/projects/${id}/workflow/start`, {
      method: 'POST',
      body: json(body),
    }),
  continueWorkflow: (id: string) =>
    request<{ workflow: WorkflowRun; job: Job }>(`/api/projects/${id}/workflow/continue`, { method: 'POST' }),
  cancelWorkflow: (id: string) =>
    request<{ jobs: number; workflows: number }>(`/api/projects/${id}/workflow/cancel`, { method: 'POST' }),
  workflow: (id: string) =>
    request<{ workflow: WorkflowRun | null; history: WorkflowRun[]; jobs: Job[] }>(`/api/projects/${id}/workflow`),
  jobs: (projectId?: string) =>
    request<Job[]>(`/api/jobs${projectId ? `?project_id=${encodeURIComponent(projectId)}` : ''}`),
  job: (jobId: string) => request<Job>(`/api/jobs/${jobId}`),
  cancelJob: (jobId: string) => request<Job>(`/api/jobs/${jobId}/cancel`, { method: 'POST' }),
  agents: () => request<{ agents: AgentInfo[] }>('/api/agents'),
  agentRuns: (id: string, stage?: string) =>
    request<AgentRun[]>(
      `/api/projects/${id}/agent-runs${stage ? `?stage=${encodeURIComponent(stage)}` : ''}`,
    ),
  agentLogs: (runId: string) => request<AgentLog[]>(`/api/agent-runs/${runId}/logs`),

  // --- model, provider, pengaturan ------------------------------------------
  models: (category?: string) =>
    request<{ models: ModelEntry[]; categories: string[] }>(
      `/api/models${category ? `?category=${encodeURIComponent(category)}` : ''}`,
    ),
  testModel: (key: string) =>
    request<ModelHealth>(`/api/models/${encodeURIComponent(key)}/test`, { method: 'POST' }),
  providers: () => request<Provider[]>('/api/providers'),
  setProviderKey: (key: string, apiKey: string, baseUrl?: string) =>
    request<{ key: string; configured: boolean; hint: string }>(`/api/providers/${key}/key`, {
      method: 'PUT',
      body: json({ api_key: apiKey, base_url: baseUrl }),
    }),
  deleteProviderKey: (key: string) =>
    request<{ key: string; configured: boolean }>(`/api/providers/${key}/key`, { method: 'DELETE' }),
  testProvider: (key: string) =>
    request<{ provider: string; ok: boolean; results: ModelHealth[] }>(`/api/providers/${key}/test`, {
      method: 'POST',
    }),
  settings: () =>
    request<{ values: Record<string, any>; categories: string[]; defaults: Record<string, any> }>('/api/settings'),
  updateSettings: (values: Record<string, unknown>) =>
    request<{ values: Record<string, any> }>('/api/settings', { method: 'PUT', body: json({ values }) }),
  resetSettings: () => request<{ values: Record<string, any> }>('/api/settings/reset', { method: 'POST' }),

  // --- TTS ------------------------------------------------------------------
  ttsVoices: () =>
    request<{ adapter: string; voices: { id: string; name: string; lang: string; gender: string }[] }>(
      '/api/tts/voices',
    ),
  ttsPreview: (body: { text: string; speaker: number; speed: number; lang: string; model?: string }) =>
    request<{ url: string; duration: number; provider: string; model: string; adapter: string }>(
      '/api/tts/preview',
      { method: 'POST', body: json(body) },
    ),
};
