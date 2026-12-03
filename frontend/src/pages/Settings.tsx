/** Settings: mode, render, audio, workflow, resource, autentikasi, dan tentang aplikasi. */

import { useEffect, useState } from 'react';
import { RotateCcw, Save, ShieldCheck } from 'lucide-react';

import { api } from '../api';
import { JsonEditor } from '../components/JsonEditor';
import { Badge, Button, Card, Field, Input, Select, Toggle } from '../components/ui';
import { useApp } from '../store';
import { TRANSITIONS, type Mode } from '../types';

export default function SettingsPage() {
  const { settings, health, authEnabled, guard, refreshCatalog, bootstrap } = useApp();
  const [draft, setDraft] = useState<Record<string, any>>(settings);
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [authMessage, setAuthMessage] = useState<string | null>(null);

  useEffect(() => setDraft(settings), [JSON.stringify(settings)]);

  const update = (patch: Record<string, unknown>) => setDraft((current) => ({ ...current, ...patch }));

  const save = () =>
    guard(async () => {
      await api.updateSettings(draft);
      await refreshCatalog();
    }, 'Pengaturan disimpan');

  const reset = () => {
    if (!window.confirm('Kembalikan semua pengaturan ke nilai bawaan?')) return;
    void guard(async () => {
      const result = await api.resetSettings();
      setDraft(result.values);
      await refreshCatalog();
    }, 'Pengaturan direset');
  };

  const setupAuth = () =>
    guard(async () => {
      await api.setupAuth(username, password);
      setPassword('');
      setAuthMessage('Autentikasi diaktifkan. Anda tetap masuk dengan token saat ini.');
      await bootstrap();
    });

  const disableAuth = () =>
    guard(async () => {
      await api.disableAuth();
      setAuthMessage('Autentikasi dinonaktifkan.');
      await bootstrap();
    });

  const dirty = JSON.stringify(draft) !== JSON.stringify(settings);
  const resources: Record<string, number> = draft.resources ?? {};

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-100">Settings</h1>
          <p className="text-xs text-slate-400">Pengaturan disimpan di database dan berlaku untuk semua proyek.</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" icon={<RotateCcw className="h-4 w-4" />} onClick={reset}>
            Reset
          </Button>
          <Button icon={<Save className="h-4 w-4" />} disabled={!dirty} onClick={save}>
            Simpan
          </Button>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Mode operasi">
          <Field label="Mode">
            <Select value={draft.mode ?? 'local'} onChange={(event) => update({ mode: event.target.value as Mode })}>
              <option value="local">Local AI</option>
              <option value="free_cloud">Free Cloud</option>
              <option value="hybrid">Hybrid</option>
            </Select>
          </Field>
          <div className="mt-3 space-y-2">
            <Toggle
              checked={Boolean(draft.review_each_stage)}
              onChange={(value) => update({ review_each_stage: value })}
              label="Review tiap tahap"
              description="Nilai bawaan saat workflow baru dijalankan."
            />
            <Toggle
              checked={Boolean(draft.auto_fix)}
              onChange={(value) => update({ auto_fix: value })}
              label="Perbaikan otomatis setelah QC"
            />
          </div>
        </Card>

        <Card title="Render">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Resolusi">
              <Input value={draft.resolution ?? '1280x720'} onChange={(event) => update({ resolution: event.target.value })} placeholder="1280x720" />
            </Field>
            <Field label="FPS">
              <Input type="number" min={12} max={60} value={draft.fps ?? 24} onChange={(event) => update({ fps: Number(event.target.value) })} />
            </Field>
            <Field label="Transisi">
              <Select value={draft.transition ?? 'fade'} onChange={(event) => update({ transition: event.target.value })}>
                {TRANSITIONS.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Durasi transisi (dtk)">
              <Input type="number" min={0} max={2} step={0.1} value={draft.transition_sec ?? 0.5} onChange={(event) => update({ transition_sec: Number(event.target.value) })} />
            </Field>
          </div>
          <div className="mt-3">
            <Toggle checked={Boolean(draft.burn_subtitles)} onChange={(value) => update({ burn_subtitles: value })} label="Bakarkan subtitle ke video" />
          </div>
        </Card>

        <Card title="Audio">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Speaker narator">
              <Input type="number" min={0} max={20} value={draft.narrator_speaker ?? 0} onChange={(event) => update({ narrator_speaker: Number(event.target.value) })} />
            </Field>
            <Field label="Speed narator">
              <Input type="number" step={0.05} min={0.5} max={2} value={draft.narrator_speed ?? 1} onChange={(event) => update({ narrator_speed: Number(event.target.value) })} />
            </Field>
            <Field label="Bahasa TTS">
              <Select value={draft.tts_lang ?? 'id'} onChange={(event) => update({ tts_lang: event.target.value })}>
                <option value="id">Indonesia</option>
                <option value="en">English</option>
              </Select>
            </Field>
            <Field label="Gain musik">
              <Input type="number" step={0.01} min={0} max={1} value={draft.music_gain ?? 0.22} onChange={(event) => update({ music_gain: Number(event.target.value) })} />
            </Field>
            <Field label="Gain SFX">
              <Input type="number" step={0.01} min={0} max={1} value={draft.sfx_gain ?? 0.55} onChange={(event) => update({ sfx_gain: Number(event.target.value) })} />
            </Field>
          </div>
        </Card>

        <Card title="Resource" subtitle="Batas pemakaian bersamaan per jenis resource.">
          <div className="grid gap-3 sm:grid-cols-2">
            {Object.entries(resources).map(([key, value]) => (
              <Field key={key} label={key}>
                <Input
                  type="number"
                  min={1}
                  max={8}
                  value={value}
                  onChange={(event) => update({ resources: { ...resources, [key]: Number(event.target.value) } })}
                />
              </Field>
            ))}
          </div>
          <p className="mt-2 text-[11px] text-slate-500">Pada mesin kecil (RAM 3 GB), pertahankan local-llm dan local-audio = 1.</p>
        </Card>
      </div>

      <Card title="Konfigurasi lanjutan" subtitle="Default model per kategori, preset cloud, dan ID model.">
        <div className="grid gap-3 lg:grid-cols-3">
          <Field label="Default lokal">
            <JsonEditor value={draft.defaults ?? {}} onChange={(value) => update({ defaults: value })} rows={10} />
          </Field>
          <Field label="Default Free Cloud">
            <JsonEditor value={draft.cloud_defaults ?? {}} onChange={(value) => update({ cloud_defaults: value })} rows={10} />
          </Field>
          <Field label="ID model cloud">
            <JsonEditor value={draft.model_ids ?? {}} onChange={(value) => update({ model_ids: value })} rows={10} />
          </Field>
        </div>
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card
          title="Autentikasi"
          subtitle="Opsional: satu akun lokal + JWT. Default tanpa login."
          actions={<Badge tone={authEnabled ? 'emerald' : 'slate'}>{authEnabled ? 'Aktif' : 'Nonaktif'}</Badge>}
        >
          {authEnabled ? (
            <Button variant="secondary" icon={<ShieldCheck className="h-4 w-4" />} onClick={disableAuth}>
              Nonaktifkan autentikasi
            </Button>
          ) : (
            <div className="grid gap-3 sm:grid-cols-[1fr_1fr_auto]">
              <Field label="Username">
                <Input value={username} onChange={(event) => setUsername(event.target.value)} />
              </Field>
              <Field label="Password (min. 6 karakter)">
                <Input type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
              </Field>
              <div className="flex items-end">
                <Button disabled={password.length < 6} onClick={setupAuth}>
                  Aktifkan
                </Button>
              </div>
            </div>
          )}
          {authMessage && <p className="mt-2 text-xs text-emerald-300">{authMessage}</p>}
        </Card>

        <Card title="Tentang">
          <dl className="grid grid-cols-[120px_1fr] gap-y-1.5 text-xs">
            <dt className="text-slate-500">Aplikasi</dt>
            <dd className="text-slate-300">
              {health?.app ?? 'D4-AI Studio'} v{health?.version ?? '—'}
            </dd>
            <dt className="text-slate-500">Database</dt>
            <dd className="text-slate-300">{health?.database.ok ? 'SQLite (WAL)' : 'Bermasalah'}</dd>
            <dt className="text-slate-500">FFmpeg</dt>
            <dd className="truncate text-slate-300">{health?.ffmpeg.version ?? '—'}</dd>
            <dt className="text-slate-500">Worker</dt>
            <dd className="text-slate-300">{health?.worker.running ? 'Berjalan' : 'Berhenti'}</dd>
          </dl>
        </Card>
      </div>
    </div>
  );
}
