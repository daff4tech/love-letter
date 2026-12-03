/** Utilitas format dan pemetaan status. */

import type { JobStatus, StageKey, StageStatus } from '../types';

export function cn(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(' ');
}

export function formatDate(value?: string | null): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' });
}

export function formatTime(ts: number): string {
  return new Date(ts * 1000).toLocaleTimeString('id-ID', { hour12: false });
}

export function formatBytes(bytes?: number): string {
  if (!bytes) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  let value = bytes;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value.toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

export function formatDuration(seconds?: number | null): string {
  if (seconds === null || seconds === undefined) return '—';
  const total = Math.max(0, Math.round(seconds * 10) / 10);
  const minutes = Math.floor(total / 60);
  const rest = total - minutes * 60;
  return minutes > 0 ? `${minutes}m ${rest.toFixed(1)}d` : `${rest.toFixed(1)} dtk`;
}

export type Tone = 'slate' | 'blue' | 'emerald' | 'amber' | 'red' | 'indigo' | 'violet';

export function stageStatusTone(status: StageStatus | string): Tone {
  switch (status) {
    case 'running':
      return 'blue';
    case 'completed':
      return 'emerald';
    case 'failed':
      return 'red';
    case 'waiting_user':
      return 'amber';
    case 'cancelled':
      return 'slate';
    default:
      return 'slate';
  }
}

export function stageStatusLabel(status: StageStatus | string): string {
  switch (status) {
    case 'pending':
      return 'Menunggu';
    case 'running':
      return 'Berjalan';
    case 'completed':
      return 'Selesai';
    case 'failed':
      return 'Gagal';
    case 'waiting_user':
      return 'Menunggu pengguna';
    case 'cancelled':
      return 'Dibatalkan';
    default:
      return status;
  }
}

export function jobStatusTone(status: JobStatus | string): Tone {
  switch (status) {
    case 'Running':
      return 'blue';
    case 'Completed':
      return 'emerald';
    case 'Failed':
      return 'red';
    case 'Waiting for User':
      return 'amber';
    case 'Cancelled':
      return 'slate';
    default:
      return 'slate';
  }
}

export function jobStatusLabel(status: JobStatus | string): string {
  switch (status) {
    case 'Pending':
      return 'Menunggu';
    case 'Running':
      return 'Berjalan';
    case 'Completed':
      return 'Selesai';
    case 'Failed':
      return 'Gagal';
    case 'Waiting for User':
      return 'Menunggu pengguna';
    case 'Cancelled':
      return 'Dibatalkan';
    default:
      return status;
  }
}

export function workflowStatusLabel(status: string): string {
  switch (status) {
    case 'active':
      return 'Berjalan';
    case 'waiting_user':
      return 'Menunggu pengguna';
    case 'done':
      return 'Selesai';
    case 'failed':
      return 'Gagal';
    case 'cancelled':
      return 'Dibatalkan';
    default:
      return status;
  }
}

export function modelStatusTone(status: string): Tone {
  switch (status) {
    case 'Tersedia':
      return 'emerald';
    case 'Butuh API key':
      return 'amber';
    case 'Butuh GPU':
      return 'violet';
    default:
      return 'slate';
  }
}

export function eventLabel(type: string): string {
  const labels: Record<string, string> = {
    'stage.updated': 'Tahap diperbarui',
    'agent.started': 'Agent mulai',
    'agent.log': 'Log agent',
    'agent.finished': 'Agent selesai',
    'asset.created': 'Aset baru',
    'asset.deleted': 'Aset dihapus',
    'job.created': 'Job dibuat',
    'job.updated': 'Job diperbarui',
    'workflow.updated': 'Workflow diperbarui',
    'scene.updated': 'Scene diperbarui',
    'project.updated': 'Proyek diperbarui',
    'character.updated': 'Karakter diperbarui',
  };
  return labels[type] ?? type;
}

export function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  return String(error);
}

export function stageLabel(key: StageKey | string): string {
  const names: Record<string, string> = {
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
  return names[key] ?? key;
}
