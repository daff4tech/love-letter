/** My Projects: daftar proyek, buat baru, hapus. */

import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Film, FolderPlus, Trash2 } from 'lucide-react';

import { api } from '../api';
import { Badge, Button, Card, Empty, Field, Input, Modal, Progress, Select, Textarea } from '../components/ui';
import { formatDate } from '../lib/format';
import { useApp } from '../store';
import type { Mode } from '../types';

export default function Projects() {
  const navigate = useNavigate();
  const { projects, refreshProjects, guard, notify } = useApp();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState('');
  const [idea, setIdea] = useState('');
  const [language, setLanguage] = useState('auto');
  const [mode, setMode] = useState<Mode>('local');
  const [sceneCount, setSceneCount] = useState(3);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void refreshProjects();
  }, []);

  const create = async () => {
    if (!name.trim()) {
      notify('Nama proyek wajib diisi.', 'error');
      return;
    }
    setBusy(true);
    const project = await guard(() =>
      api.createProject({
        name: name.trim(),
        idea: idea.trim(),
        language,
        mode,
        settings: { scene_count: sceneCount },
      }),
    );
    setBusy(false);
    if (project) {
      await refreshProjects();
      setOpen(false);
      setName('');
      setIdea('');
      navigate(`/p/${project.id}/story`);
    }
  };

  const remove = (id: string, projectName: string) => {
    if (!window.confirm(`Hapus proyek "${projectName}" beserta semua asetnya?`)) return;
    void guard(async () => {
      await api.deleteProject(id);
      await refreshProjects();
    }, 'Proyek dihapus');
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold text-slate-100">My Projects</h1>
          <p className="text-xs text-slate-400">Kelola proyek video berbasis AI.</p>
        </div>
        <Button icon={<FolderPlus className="h-4 w-4" />} onClick={() => setOpen(true)}>
          Buat Proyek
        </Button>
      </div>

      {projects.length === 0 ? (
        <Empty
          title="Belum ada proyek"
          description="Mulai dengan ide singkat; 10 agent akan mengembangkannya menjadi video."
          action={<Button onClick={() => setOpen(true)}>Buat Proyek</Button>}
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {projects.map((project) => {
            const statuses = Object.values(project.stage_summary);
            const done = statuses.filter((status) => status === 'completed').length;
            const failed = statuses.includes('failed');
            const running = statuses.includes('running');
            return (
              <Card key={project.id} className="flex flex-col">
                <div className="flex items-start justify-between gap-2">
                  <button
                    onClick={() => navigate(`/p/${project.id}/story`)}
                    className="text-left text-sm font-semibold text-slate-100 hover:text-indigo-300"
                  >
                    {project.name}
                  </button>
                  <Badge tone={project.has_final ? 'emerald' : failed ? 'red' : running ? 'blue' : 'slate'}>
                    {project.has_final ? 'Final siap' : failed ? 'Ada tahap gagal' : running ? 'Berjalan' : `${done}/${statuses.length}`}
                  </Badge>
                </div>
                <p className="mt-2 line-clamp-3 min-h-10 text-xs text-slate-400">{project.idea || 'Belum ada ide.'}</p>
                <Progress value={done / Math.max(statuses.length, 1)} className="mt-3" />
                <div className="mt-3 flex items-center justify-between text-[11px] text-slate-500">
                  <span>
                    {project.scene_count} scene · {project.mode}
                  </span>
                  <span>{formatDate(project.updated_at)}</span>
                </div>
                <div className="mt-3 flex items-center gap-2">
                  <Button size="sm" onClick={() => navigate(`/p/${project.id}/story`)}>
                    Buka
                  </Button>
                  {project.has_final && (
                    <Button
                      size="sm"
                      variant="secondary"
                      icon={<Film className="h-3.5 w-3.5" />}
                      onClick={() => navigate(`/p/${project.id}/editor`)}
                    >
                      Video
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant="ghost"
                    icon={<Trash2 className="h-3.5 w-3.5" />}
                    onClick={() => remove(project.id, project.name)}
                    className="ml-auto text-red-400"
                  >
                    Hapus
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <Modal
        open={open}
        title="Buat Proyek Baru"
        onClose={() => setOpen(false)}
        footer={
          <>
            <Button variant="ghost" onClick={() => setOpen(false)}>
              Batal
            </Button>
            <Button loading={busy} onClick={() => void create()}>
              Buat
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          <Field label="Nama proyek">
            <Input value={name} onChange={(event) => setName(event.target.value)} placeholder="Mis. Kucing di Kota Hujan" />
          </Field>
          <Field label="Ide cerita" hint="Satu atau dua kalimat. Bisa diubah nanti di Story Studio.">
            <Textarea
              rows={4}
              value={idea}
              onChange={(event) => setIdea(event.target.value)}
              placeholder="Seekor kucing kecil mencari jalan pulang di kota yang hujan pada malam hari."
            />
          </Field>
          <div className="grid gap-3 sm:grid-cols-3">
            <Field label="Bahasa">
              <Select value={language} onChange={(event) => setLanguage(event.target.value)}>
                <option value="auto">Otomatis</option>
                <option value="id">Indonesia</option>
                <option value="en">English</option>
              </Select>
            </Field>
            <Field label="Mode">
              <Select value={mode} onChange={(event) => setMode(event.target.value as Mode)}>
                <option value="local">Local AI</option>
                <option value="free_cloud">Free Cloud</option>
                <option value="hybrid">Hybrid</option>
              </Select>
            </Field>
            <Field label="Jumlah scene">
              <Input
                type="number"
                min={1}
                max={8}
                value={sceneCount}
                onChange={(event) => setSceneCount(Number(event.target.value) || 3)}
              />
            </Field>
          </div>
        </div>
      </Modal>
    </div>
  );
}
