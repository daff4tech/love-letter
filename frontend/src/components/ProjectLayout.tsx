/** Tata letak halaman proyek: memuat proyek, menampilkan header dan pipeline 13 tahap. */

import { useEffect } from 'react';
import { Link, Outlet, useNavigate, useParams } from 'react-router-dom';
import { CheckCircle2, PauseCircle, Play, Square, XCircle } from 'lucide-react';

import { api } from '../api';
import { cn, stageStatusLabel, stageStatusTone, workflowStatusLabel } from '../lib/format';
import { useApp } from '../store';
import { STAGE_PAGE } from '../types';
import { Badge, Button, Dot, Spinner } from './ui';

export function ProjectLayout() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { project, openProject, loading, error } = useApp();

  useEffect(() => {
    if (id && project?.project.id !== id) void openProject(id);
  }, [id]);

  if (project && project.project.id === id) {
    return (
      <div className="space-y-5">
        <ProjectHeader />
        <Outlet />
      </div>
    );
  }
  if (error) {
    return (
      <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-6 text-sm text-red-300">
        <p className="font-medium">Proyek tidak bisa dimuat.</p>
        <p className="mt-1 text-xs">{error}</p>
        <Link to="/projects" className="mt-3 inline-block text-xs underline">
          Kembali ke My Projects
        </Link>
      </div>
    );
  }
  return <Spinner label={loading ? 'Memuat proyek…' : 'Menyiapkan…'} />;
}

export function ProjectHeader() {
  const navigate = useNavigate();
  const { project, workflow, jobs, guard, refreshCurrent } = useApp();
  if (!project) return null;
  const { project: info, stages } = project;

  const busy = jobs.some(
    (job) => job.project_id === info.id && (job.status === 'Running' || job.status === 'Pending'),
  );
  const waiting = workflow?.status === 'waiting_user';
  const completed = stages.filter((stage) => stage.status === 'completed').length;

  const start = () =>
    guard(async () => {
      const result = await api.startWorkflow(info.id, {});
      await refreshCurrent();
      return result;
    }, 'Workflow dimulai');

  const resume = () =>
    guard(async () => {
      const result = await api.continueWorkflow(info.id);
      await refreshCurrent();
      return result;
    }, 'Workflow dilanjutkan');

  const cancel = () =>
    guard(async () => {
      const result = await api.cancelWorkflow(info.id);
      await refreshCurrent();
      return result;
    }, 'Workflow dibatalkan');

  return (
    <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-lg font-semibold text-slate-100">{info.name}</h1>
            <Badge tone={info.status === 'completed' ? 'emerald' : info.status === 'failed' ? 'red' : info.status === 'waiting_user' ? 'amber' : 'slate'}>
              {info.status}
            </Badge>
            {workflow && <Badge tone={workflow.status === 'done' ? 'emerald' : workflow.status === 'failed' ? 'red' : workflow.status === 'waiting_user' ? 'amber' : 'blue'}>{workflowStatusLabel(workflow.status)}</Badge>}
            <span className="text-xs text-slate-500">
              {completed}/{stages.length} tahap selesai
            </span>
          </div>
          <p className="mt-1 max-w-3xl text-xs text-slate-400">{info.idea || 'Belum ada ide. Isi di Story Studio.'}</p>
          {workflow?.message && <p className="mt-1 text-xs text-amber-300">{workflow.message}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {waiting ? (
            <Button icon={<Play className="h-4 w-4" />} onClick={resume}>
              Lanjutkan
            </Button>
          ) : (
            <Button icon={<Play className="h-4 w-4" />} onClick={start} disabled={busy}>
              Jalankan Workflow
            </Button>
          )}
          <Button variant="secondary" icon={<Square className="h-4 w-4" />} onClick={cancel} disabled={!busy && !waiting}>
            Batalkan
          </Button>
          <Button variant="ghost" onClick={() => navigate(`/p/${info.id}/agents`)}>
            Kontrol lengkap
          </Button>
        </div>
      </div>

      <ol className="flex flex-wrap gap-1.5">
        {stages.map((stage) => {
          const page = STAGE_PAGE[stage.key] ?? 'agents';
          const tone = stageStatusTone(stage.status);
          return (
            <li key={stage.key}>
              <button
                onClick={() => navigate(`/p/${info.id}/${page}`)}
                title={`${stage.name}: ${stageStatusLabel(stage.status)}${stage.error ? ` — ${stage.error}` : ''}`}
                className={cn(
                  'flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs transition',
                  tone === 'emerald' && 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200',
                  tone === 'blue' && 'border-blue-500/40 bg-blue-500/15 text-blue-200',
                  tone === 'red' && 'border-red-500/40 bg-red-500/10 text-red-200',
                  tone === 'amber' && 'border-amber-500/40 bg-amber-500/10 text-amber-200',
                  tone === 'slate' && 'border-slate-800 bg-slate-950 text-slate-400 hover:border-slate-700',
                )}
              >
                {tone === 'emerald' && <CheckCircle2 className="h-3.5 w-3.5" />}
                {tone === 'red' && <XCircle className="h-3.5 w-3.5" />}
                {tone === 'amber' && <PauseCircle className="h-3.5 w-3.5" />}
                {(tone === 'blue' || tone === 'slate') && <Dot tone={tone} pulse={tone === 'blue'} />}
                <span>
                  {stage.order_index}. {stage.name}
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
