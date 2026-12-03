/** Dashboard: ringkasan proyek, antrean job, aktivitas agent, dan kesehatan model. */

import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Activity, Briefcase, Cpu, FolderKanban, RefreshCw } from 'lucide-react';

import { Badge, Button, Card, Dot, Empty, Progress } from '../components/ui';
import {
  eventLabel,
  formatDate,
  formatTime,
  jobStatusLabel,
  jobStatusTone,
  stageStatusTone,
} from '../lib/format';
import { useApp } from '../store';
import { CATEGORY_LABELS } from '../types';

export default function Dashboard() {
  const navigate = useNavigate();
  const {
    projects,
    jobs,
    events,
    models,
    modelHealth,
    health,
    refreshModelsHealth,
    refreshProjects,
    refreshJobs,
  } = useApp();

  useEffect(() => {
    void refreshProjects();
    void refreshJobs();
    void refreshModelsHealth();
  }, []);

  const activeJobs = jobs.filter((job) => job.status === 'Running' || job.status === 'Pending');
  const healthValues = Object.values(modelHealth);
  const ready = healthValues.filter((item) => item.ok).length;
  const recent = [...projects].sort((a, b) => b.updated_at.localeCompare(a.updated_at)).slice(0, 6);
  const activity = [...events].reverse().slice(0, 14);
  const busy = Boolean(healthValues.length === 0);

  const stats = [
    { label: 'Proyek', value: projects.length, icon: FolderKanban, tone: 'text-indigo-400' },
    { label: 'Job aktif', value: activeJobs.length, icon: Briefcase, tone: 'text-blue-400' },
    {
      label: 'Model siap',
      value: healthValues.length ? `${ready}/${healthValues.length}` : '—',
      icon: Cpu,
      tone: 'text-emerald-400',
    },
    { label: 'Mode', value: health?.mode ?? 'local', icon: Activity, tone: 'text-amber-400' },
  ];

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.label} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">{stat.label}</span>
              <stat.icon className={`h-4 w-4 ${stat.tone}`} />
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-100">{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card
          title="Proyek terakhir"
          actions={
            <Button variant="ghost" size="sm" onClick={() => navigate('/projects')}>
              Semua proyek
            </Button>
          }
        >
          {recent.length === 0 ? (
            <Empty
              title="Belum ada proyek"
              description="Buat proyek pertama di My Projects."
              action={<Button onClick={() => navigate('/projects')}>Buat Proyek</Button>}
            />
          ) : (
            <ul className="space-y-2">
              {recent.map((project) => {
                const statuses = Object.values(project.stage_summary);
                const done = statuses.filter((status) => status === 'completed').length;
                return (
                  <li key={project.id}>
                    <button
                      onClick={() => navigate(`/p/${project.id}/story`)}
                      className="w-full rounded-lg border border-slate-800 bg-slate-950 p-3 text-left transition hover:border-slate-700"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="truncate text-sm font-medium text-slate-100">{project.name}</span>
                        <Badge tone={project.has_final ? 'emerald' : stageStatusTone(statuses.includes('failed') ? 'failed' : statuses.includes('running') ? 'running' : 'pending')}>
                          {project.has_final ? 'Video final siap' : `${done}/${statuses.length} tahap`}
                        </Badge>
                      </div>
                      <p className="mt-1 truncate text-xs text-slate-500">{project.idea || 'Belum ada ide'}</p>
                      <Progress value={done / Math.max(statuses.length, 1)} className="mt-2" />
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        <Card
          title="Antrean job"
          actions={
            <Button variant="ghost" size="sm" icon={<RefreshCw className="h-3.5 w-3.5" />} onClick={() => void refreshJobs()}>
              Segarkan
            </Button>
          }
        >
          {jobs.length === 0 ? (
            <Empty title="Belum ada job" description="Job muncul saat workflow atau tahap dijalankan." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-slate-500">
                  <tr>
                    <th className="pb-2">Waktu</th>
                    <th className="pb-2">Jenis</th>
                    <th className="pb-2">Tahap</th>
                    <th className="pb-2">Status</th>
                    <th className="pb-2">Pesan</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {jobs.slice(0, 8).map((job) => (
                    <tr key={job.id}>
                      <td className="py-2 pr-2 whitespace-nowrap text-slate-500">{formatDate(job.created_at)}</td>
                      <td className="py-2 pr-2 text-slate-300">{job.kind}</td>
                      <td className="py-2 pr-2 text-slate-300">{job.stage_key ?? '—'}</td>
                      <td className="py-2 pr-2">
                        <Badge tone={jobStatusTone(job.status)}>{jobStatusLabel(job.status)}</Badge>
                      </td>
                      <td className="max-w-48 truncate py-2 text-slate-400">{job.error ?? job.message}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Aktivitas agent terakhir">
          {activity.length === 0 ? (
            <Empty title="Belum ada aktivitas" description="Event real-time akan muncul di sini." />
          ) : (
            <ul className="space-y-1.5 text-xs">
              {activity.map((event) => (
                <li key={event.id} className="flex gap-2">
                  <span className="shrink-0 text-slate-600">{formatTime(event.ts)}</span>
                  <span className="shrink-0 text-indigo-400">{eventLabel(event.type)}</span>
                  <span className="truncate text-slate-400">
                    {event.stage ?? event.agent_name ?? event.kind ?? ''}
                    {event.message ? ` — ${event.message}` : ''}
                    {event.status ? ` — ${event.status}` : ''}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card
          title="Kesehatan model"
          actions={
            <Button variant="ghost" size="sm" loading={busy} icon={<RefreshCw className="h-3.5 w-3.5" />} onClick={() => void refreshModelsHealth()}>
              Periksa
            </Button>
          }
        >
          {healthValues.length === 0 ? (
            <Empty title="Belum diperiksa" description="Klik Periksa untuk menguji semua adapter." />
          ) : (
            <ul className="space-y-1.5 text-xs">
              {models
                .filter((model) => model.implemented)
                .map((model) => {
                  const status = modelHealth[model.key];
                  return (
                    <li key={model.key} className="flex items-start gap-2">
                      <span className="mt-1">
                        <Dot tone={status?.ok ? 'emerald' : 'red'} />
                      </span>
                      <span className="w-20 shrink-0 text-slate-500">{CATEGORY_LABELS[model.category] ?? model.category}</span>
                      <span className="w-36 shrink-0 truncate text-slate-200">{model.name}</span>
                      <span className="truncate text-slate-500">{status?.detail ?? '—'}</span>
                    </li>
                  );
                })}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
