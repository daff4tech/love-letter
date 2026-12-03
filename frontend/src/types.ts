/** Tipe data yang dibagi dengan API backend. */

export type StageKey =
  | 'create_project'
  | 'idea'
  | 'research'
  | 'script'
  | 'storyboard'
  | 'characters'
  | 'images'
  | 'animation'
  | 'voice'
  | 'audio'
  | 'edit'
  | 'qc'
  | 'final';

export type StageStatus = 'pending' | 'running' | 'completed' | 'failed' | 'waiting_user' | 'cancelled';
export type JobStatus = 'Pending' | 'Running' | 'Completed' | 'Failed' | 'Waiting for User' | 'Cancelled';
export type Mode = 'local' | 'free_cloud' | 'hybrid';

export interface Project {
  id: string;
  name: string;
  description: string;
  idea: string;
  language: string;
  mode: Mode;
  status: string;
  settings: Record<string, any>;
  created_at: string;
  updated_at: string;
  stage_summary: Record<string, StageStatus>;
  scene_count: number;
  has_final: boolean;
}

export interface Stage {
  id: string;
  key: StageKey;
  name: string;
  order_index: number;
  status: StageStatus;
  needs_approval: boolean;
  error: string | null;
  updated_at: string;
  version_no: number;
  data: Record<string, any>;
  agent: string | null;
}

export interface StageVersion {
  id: string;
  version_no: number;
  note: string;
  created_by: string;
  created_at: string;
  data: Record<string, any>;
}

export interface Asset {
  id: string;
  project_id: string;
  scene_id: string | null;
  kind: string;
  name: string;
  url: string;
  mime: string;
  size_bytes: number;
  meta: Record<string, any>;
  version_no: number;
  is_current: boolean;
  provider: string;
  model: string;
  created_at: string;
}

export interface DialogueLine {
  character: string;
  line: string;
}

export interface Shot {
  composition: string;
  angle: string;
  movement: string;
  mood: string;
  lighting: string;
}

export interface CameraMove {
  direction: 'in' | 'out' | 'left' | 'right' | 'up' | 'down' | 'static';
  strength: number;
  rotation: number;
}

export interface VoiceLine {
  role: 'narrator' | 'character';
  character: string;
  text: string;
  speaker: number;
  speed: number;
  lang: string;
}

export interface SceneSpec {
  title: string;
  narration: string;
  dialogue: DialogueLine[];
  visual: string;
  shot: Shot;
  duration_sec: number;
  sfx: string[];
  ambience: string;
  music_mood: string;
  image_prompt: string;
  negative_prompt: string;
  seed: number | null;
  animation_prompt: string;
  camera: CameraMove;
  voice_lines: VoiceLine[];
  subtitle: string;
}

export interface Scene {
  id: string;
  project_id: string;
  order_index: number;
  spec: SceneSpec;
  status: string;
  revision: number;
  updated_at: string;
  assets: Record<string, Asset[]>;
}

export interface Character {
  id: string;
  name: string;
  spec: Record<string, any>;
  revision: number;
  updated_at: string;
  references: Asset[];
}

export interface ProjectDetail {
  project: Project;
  stages: Stage[];
  scenes: Scene[];
  characters: Character[];
  assets: Asset[];
}

export interface Job {
  id: string;
  project_id: string | null;
  kind: string;
  stage_key: string | null;
  payload: Record<string, any>;
  status: JobStatus;
  priority: number;
  resource: string;
  attempts: number;
  max_attempts: number;
  progress: number;
  message: string;
  error: string | null;
  result: Record<string, any>;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface AgentRun {
  id: string;
  project_id: string;
  stage_key: StageKey;
  agent_key: string;
  agent_name: string;
  status: JobStatus;
  input: Record<string, any>;
  output: Record<string, any>;
  error: string | null;
  attempt: number;
  job_id: string | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
}

export interface AgentLog {
  id: number;
  agent_run_id: string;
  level: string;
  message: string;
  created_at: string;
}

export interface WorkflowRun {
  id: string;
  project_id: string;
  status: 'active' | 'waiting_user' | 'done' | 'failed' | 'cancelled';
  from_stage: StageKey;
  to_stage: StageKey;
  review: boolean;
  auto_fix: boolean;
  options: Record<string, any>;
  message: string;
  created_at: string;
  updated_at: string;
}

export interface AgentInfo {
  stage: StageKey;
  stage_name: string;
  order: number;
  agent: string | null;
  agent_name: string;
  role: string;
  description: string;
  scene_regenerate: boolean;
}

export interface ModelEntry {
  key: string;
  name: string;
  category: string;
  adapter: string;
  provider: string;
  provider_key: string;
  mode: 'local' | 'cloud';
  ai: boolean;
  tested: boolean;
  license: string;
  hardware: string;
  cost: string;
  notes: string;
  docs_url: string;
  integration: string;
  requires_key: boolean;
  requires_gpu: boolean;
  implemented: boolean;
  configured: boolean;
  status: string;
  is_default: boolean;
  checked_at: string;
}

export interface ModelHealth {
  key: string;
  ok: boolean;
  detail: string;
  latency_ms?: number;
  status?: string;
  [key: string]: any;
}

export interface Provider {
  key: string;
  name: string;
  categories: string[];
  base_url: string;
  auth_style: string;
  enabled: boolean;
  requires_key: boolean;
  tested: boolean;
  docs_url: string;
  key_url: string;
  free_tier_note: string;
  notes: string;
  configured: boolean;
  hint: string;
  is_default: boolean;
}

export interface Health {
  status: string;
  app: string;
  version: string;
  mode: Mode;
  database: { ok: boolean; detail?: string };
  ffmpeg: { ok: boolean; version: string };
  worker: { running: boolean; active_jobs: string[] };
  resources: Record<string, { capacity: number; in_use: number; waiting: number }>;
  auth_enabled: boolean;
}

export interface AppEvent {
  id: number;
  type: string;
  project_id: string | null;
  ts: number;
  [key: string]: any;
}

export interface LogEntry {
  id: string;
  ts: number;
  project_id: string | null;
  agent: string;
  agent_name: string;
  stage: string;
  level: string;
  message: string;
}

export const STAGE_KEYS: StageKey[] = [
  'create_project', 'idea', 'research', 'script', 'storyboard', 'characters', 'images',
  'animation', 'voice', 'audio', 'edit', 'qc', 'final',
];

export const STAGE_NAMES: Record<StageKey, string> = {
  create_project: 'Buat Proyek',
  idea: 'Ide',
  research: 'Riset',
  script: 'Naskah',
  storyboard: 'Storyboard',
  characters: 'Karakter',
  images: 'Gambar',
  animation: 'Animasi',
  voice: 'Suara',
  audio: 'Audio',
  edit: 'Edit',
  qc: 'QC',
  final: 'Video Final',
};

export const STAGE_DEPENDENCIES: Record<StageKey, StageKey[]> = {
  create_project: [],
  idea: ['create_project'],
  research: ['idea'],
  script: ['research'],
  storyboard: ['script'],
  characters: ['storyboard'],
  images: ['characters'],
  animation: ['images'],
  voice: ['animation'],
  audio: ['animation'],
  edit: ['voice', 'audio'],
  qc: ['edit'],
  final: ['qc'],
};

/** Halaman studio untuk tiap tahap (null = tidak punya halaman khusus). */
export const STAGE_PAGE: Record<StageKey, string | null> = {
  create_project: 'story',
  idea: 'story',
  research: 'story',
  script: 'story',
  storyboard: 'storyboard',
  characters: 'characters',
  images: 'images',
  animation: 'animation',
  voice: 'audio',
  audio: 'audio',
  edit: 'editor',
  qc: 'editor',
  final: 'editor',
};

export const CATEGORIES = ['llm', 'tts', 'stt', 'image', 'video', 'music', 'sfx', 'upscale', 'lipsync'];

export const CATEGORY_LABELS: Record<string, string> = {
  llm: 'LLM',
  tts: 'TTS',
  stt: 'STT',
  image: 'Gambar',
  video: 'Video',
  music: 'Musik',
  sfx: 'SFX',
  upscale: 'Upscale',
  lipsync: 'Lip Sync',
};

export const MOODS = ['calm', 'happy', 'sad', 'tense', 'epic', 'mysterious', 'neutral'];
export const TRANSITIONS = ['fade', 'dissolve', 'wipeleft', 'wiperight', 'slideup', 'slidedown', 'cut'];
export const CAMERA_DIRECTIONS: CameraMove['direction'][] = ['in', 'out', 'left', 'right', 'up', 'down', 'static'];

export const EMPTY_SPEC: SceneSpec = {
  title: '',
  narration: '',
  dialogue: [],
  visual: '',
  shot: { composition: '', angle: '', movement: '', mood: '', lighting: '' },
  duration_sec: 5,
  sfx: [],
  ambience: '',
  music_mood: 'calm',
  image_prompt: '',
  negative_prompt: '',
  seed: null,
  animation_prompt: '',
  camera: { direction: 'in', strength: 0.12, rotation: 0 },
  voice_lines: [],
  subtitle: '',
};
