/** Data tiruan dan mock fetch untuk uji komponen. */

import { vi } from 'vitest';

import type { ProjectDetail } from '../types';

export const project = {
  id: 'prj_1',
  name: 'Kucing Hujan',
  description: '',
  idea: 'Seekor kucing kecil mencari jalan pulang.',
  language: 'auto',
  mode: 'local' as const,
  status: 'completed',
  settings: { scene_count: 2 },
  created_at: '2026-12-03T10:00:00Z',
  updated_at: '2026-12-03T11:00:00Z',
  stage_summary: {
    create_project: 'completed', idea: 'completed', research: 'completed', script: 'completed',
    storyboard: 'completed', characters: 'completed', images: 'completed', animation: 'completed',
    voice: 'completed', audio: 'completed', edit: 'completed', qc: 'completed', final: 'completed',
  } as Record<string, any>,
  scene_count: 2,
  has_final: true,
};

const stageNames = [
  'Buat Proyek', 'Ide', 'Riset', 'Naskah', 'Storyboard', 'Karakter', 'Gambar', 'Animasi',
  'Suara', 'Audio', 'Edit', 'QC', 'Video Final',
];
const stageKeys = [
  'create_project', 'idea', 'research', 'script', 'storyboard', 'characters', 'images',
  'animation', 'voice', 'audio', 'edit', 'qc', 'final',
];

export const detail: ProjectDetail = {
  project,
  stages: stageKeys.map((key, index) => ({
    id: `stg_${index}`,
    key: key as any,
    name: stageNames[index],
    order_index: index + 1,
    status: 'completed' as any,
    needs_approval: false,
    error: null,
    updated_at: '2026-12-03T11:00:00Z',
    version_no: 1,
    data: key === 'research' ? { concept: 'Konsep', logline: 'Logline', genre: 'drama', audience: 'umum', appeal: ['a'], themes: ['b'], risks: [], tone: 'hangat', visual_style: 'ilustrasi' } : {},
    agent: null,
  })),
  scenes: [
    {
      id: 'scn_1',
      project_id: project.id,
      order_index: 0,
      spec: {
        title: 'Hujan turun',
        narration: 'Hujan turun di kota.',
        dialogue: [],
        visual: 'Kucing di jalan basah',
        shot: { composition: 'wide', angle: 'eye', movement: 'zoom', mood: 'hangat', lighting: 'malam' },
        duration_sec: 4,
        sfx: ['rain'],
        ambience: 'city',
        music_mood: 'calm',
        image_prompt: 'kucing di jalan basah',
        negative_prompt: 'blur',
        seed: 7,
        animation_prompt: 'zoom in',
        camera: { direction: 'in', strength: 0.12, rotation: 0 },
        voice_lines: [],
        subtitle: '',
      },
      status: 'draft',
      revision: 1,
      updated_at: '2026-12-03T11:00:00Z',
      assets: {
        image: [
          {
            id: 'ast_img', project_id: project.id, scene_id: 'scn_1', kind: 'image', name: 'gambar',
            url: '/media/projects/prj_1/image/a.png', mime: 'image/png', size_bytes: 1000,
            meta: { ai: false, prompt: 'kucing' }, version_no: 1, is_current: true, provider: 'procedural',
            model: 'procedural-card-v1', created_at: '2026-12-03T11:00:00Z',
          },
        ],
        clip: [
          {
            id: 'ast_clip', project_id: project.id, scene_id: 'scn_1', kind: 'clip', name: 'klip',
            url: '/media/projects/prj_1/clip/a.mp4', mime: 'video/mp4', size_bytes: 2000,
            meta: { ai: false, duration: 4 }, version_no: 1, is_current: true, provider: 'kenburns',
            model: 'zoompan', created_at: '2026-12-03T11:00:00Z',
          },
        ],
        voice: [
          {
            id: 'ast_voice', project_id: project.id, scene_id: 'scn_1', kind: 'voice', name: 'suara',
            url: '/media/projects/prj_1/voice/a.wav', mime: 'audio/wav', size_bytes: 3000,
            meta: { ai: true, role: 'narrator', text: 'Hujan turun di kota.', speaker: 0, speed: 1, duration: 2.5, line_index: 0 },
            version_no: 1, is_current: true, provider: 'supertonic', model: 'supertonic-3',
            created_at: '2026-12-03T11:00:00Z',
          },
        ],
        sfx: [
          {
            id: 'ast_sfx', project_id: project.id, scene_id: 'scn_1', kind: 'sfx', name: 'sfx',
            url: '/media/projects/prj_1/sfx/a.wav', mime: 'audio/wav', size_bytes: 3000,
            meta: { ai: false, cues: ['rain', 'city'], duration: 4 }, version_no: 1, is_current: true,
            provider: 'procedural_sfx', model: 'numpy-dsp', created_at: '2026-12-03T11:00:00Z',
          },
        ],
        music: [
          {
            id: 'ast_music', project_id: project.id, scene_id: 'scn_1', kind: 'music', name: 'musik',
            url: '/media/projects/prj_1/music/a.wav', mime: 'audio/wav', size_bytes: 3000,
            meta: { ai: false, mood: 'calm', duration: 4 }, version_no: 1, is_current: true,
            provider: 'procedural_synth', model: 'numpy-synth', created_at: '2026-12-03T11:00:00Z',
          },
        ],
      },
    },
  ],
  characters: [
    {
      id: 'chr_1',
      name: 'Ayu',
      spec: { name: 'Ayu', role: 'protagonis', description: 'Pemilik kucing', visual_traits: ['jaket kuning'], colors: ['kuning'], consistency_tokens: ['jaket kuning'], voice_speaker: 1, voice_speed: 1 },
      revision: 1,
      updated_at: '2026-12-03T11:00:00Z',
      references: [],
    },
  ],
  assets: [
    {
      id: 'ast_final', project_id: project.id, scene_id: null, kind: 'final', name: 'Video final',
      url: '/media/projects/prj_1/final/final.mp4', mime: 'video/mp4', size_bytes: 900000,
      meta: { ai: false, duration: 8 }, version_no: 1, is_current: true, provider: 'ffmpeg', model: 'libx264',
      created_at: '2026-12-03T11:00:00Z',
    },
  ],
};

export const models = [
  {
    key: 'llama_cpp', name: 'Qwen3 0.6B', category: 'llm', adapter: 'llama_cpp', provider: '', provider_key: '',
    mode: 'local', ai: true, tested: true, license: 'Apache-2.0', hardware: 'CPU', cost: 'gratis', notes: 'Model lokal',
    docs_url: 'https://example.com', integration: 'langsung', requires_key: false, requires_gpu: false,
    implemented: true, configured: true, status: 'Tersedia', is_default: true, checked_at: '3 Des 2026',
  },
  {
    key: 'procedural', name: 'Kartu Prosedural', category: 'image', adapter: 'procedural_image', provider: '',
    provider_key: '', mode: 'local', ai: false, tested: true, license: '-', hardware: 'CPU', cost: 'gratis',
    notes: 'Bukan AI', docs_url: '', integration: 'langsung', requires_key: false, requires_gpu: false,
    implemented: true, configured: true, status: 'Tersedia', is_default: true, checked_at: '3 Des 2026',
  },
  {
    key: 'gemini', name: 'Gemini', category: 'llm', adapter: 'gemini', provider: 'Google', provider_key: 'gemini',
    mode: 'cloud', ai: true, tested: false, license: '-', hardware: 'Cloud', cost: 'free tier', notes: '',
    docs_url: 'https://example.com', integration: 'API', requires_key: true, requires_gpu: false,
    implemented: true, configured: false, status: 'Butuh API key', is_default: false, checked_at: '3 Des 2026',
  },
];

export const agents = stageKeys.map((key, index) => ({
  stage: key,
  stage_name: stageNames[index],
  order: index + 1,
  agent: index >= 2 && index <= 11 ? `agent_${index}` : null,
  agent_name: index >= 2 && index <= 11 ? `Agent ${index}` : '',
  role: '',
  description: '',
  scene_regenerate: ['images', 'animation', 'voice', 'audio'].includes(key),
}));

export const settings = {
  mode: 'local',
  defaults: { llm: 'llama_cpp', image: 'procedural' },
  cloud_defaults: { llm: 'gemini' },
  model_ids: { gemini: '' },
  resolution: '1280x720',
  fps: 24,
  transition: 'fade',
  transition_sec: 0.5,
  burn_subtitles: true,
  music_gain: 0.22,
  sfx_gain: 0.55,
  narrator_speaker: 0,
  narrator_speed: 1,
  tts_lang: 'id',
  review_each_stage: false,
  auto_fix: false,
  resources: { 'local-llm': 1, 'local-audio': 1, 'local-gpu': 1, 'local-cpu': 2, api: 4 },
};

export const health = {
  status: 'ok',
  app: 'D4-AI Studio',
  version: '0.1.0',
  mode: 'local',
  database: { ok: true },
  ffmpeg: { ok: true, version: 'ffmpeg 9.0' },
  worker: { running: true, active_jobs: [] },
  resources: {},
  auth_enabled: false,
};

export interface FetchCall {
  url: string;
  method: string;
  body: any;
}

export function mockFetch(overrides: Record<string, unknown> = {}): { calls: FetchCall[] } {
  const calls: FetchCall[] = [];
  const handler = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = (init?.method ?? 'GET').toUpperCase();
    const body = init?.body ? JSON.parse(String(init.body)) : undefined;
    calls.push({ url, method, body });
    const path = url.split('?')[0];
    let data: unknown = overrides[`${method} ${path}`] ?? overrides[path];
    if (data === undefined) {
      if (path === '/api/auth/status') data = { enabled: false, authenticated: true };
      else if (path === '/api/health') data = health;
      else if (path === '/api/health/models') data = { models: [] };
      else if (path === '/api/models') data = { models, categories: ['llm', 'image'] };
      else if (path === '/api/providers') data = [];
      else if (path === '/api/settings') data = { values: settings, categories: [], defaults: settings };
      else if (path === '/api/projects') data = method === 'POST' ? project : [project];
      else if (path === '/api/agents') data = { agents };
      else if (path === '/api/jobs') data = [];
      else if (path === `/api/projects/${project.id}`) data = method === 'DELETE' ? { deleted: project.id } : detail;
      else if (path === `/api/projects/${project.id}/workflow`) data = { workflow: null, history: [], jobs: [] };
      else if (path === `/api/projects/${project.id}/agent-runs`) data = [];
      else data = {};
    }
    return new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } });
  });
  vi.stubGlobal('fetch', handler);
  return { calls };
}
