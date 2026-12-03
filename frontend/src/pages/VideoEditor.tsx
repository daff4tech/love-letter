/** Video Editor: pratinjau video, pengaturan render, timeline, QC, dan finalisasi. */

import { useEffect, useState } from 'react';
import { CheckCircle2, Save, XCircle } from 'lucide-react';

import { api } from '../api';
import { AssetMeta, AssetPreview } from '../components/AssetPreview';
import { StageActions } from '../components/StageActions';
import { Badge, Button, Card, Empty, Field, Input, Select, Toggle } from '../components/ui';
import { cn, formatBytes, formatDuration } from '../lib/format';
import { useProject } from '../lib/useProject';
import { useApp } from '../store';
import { TRANSITIONS } from '../types';

interface Block {
  key: string;
  start: number;
  duration: number;
  label: string;
  tone: string;
}

function Track({ title, blocks, total }: { title: string; blocks: Block[]; total: number }) {
  return (
    <div className="grid grid-cols-[90px_1fr] items-center gap-2">
      <span className="text-xs text-slate-500">{title}</span>
      <div className="relative h-9 overflow-hidden rounded-md border border-slate-800 bg-slate-950">
        {blocks.map((block) => (
          <div
            key={block.key}
            title={`${block.label} · ${formatDuration(block.start)} → ${formatDuration(block.start + block.duration)}`}
            style={{ left: `${(block.start / total) * 100}%`, width: `${Math.max((block.duration / total) * 100, 0.6)}%` }}
            className={cn('absolute top-1 bottom-1 truncate rounded px-1.5 text-[10px] leading-7 text-white/90', block.tone)}
          >
            {block.label}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function VideoEditor() {
  const { project, scenes, assets, stageData } = useProject();
  const { settings, guard, refreshCatalog } = useApp();
  const edit = stageData('edit');
  const qc = stageData('qc');

  const finalAsset = assets.find((asset) => asset.kind === 'final');
  const editAsset = assets.find((asset) => asset.kind === 'edit');
  const video = finalAsset ?? editAsset;

  const [resolution, setResolution] = useState(settings.resolution ?? '1280x720');
  const [fps, setFps] = useState(settings.fps ?? 24);
  const [transition, setTransition] = useState(settings.transition ?? 'fade');
  const [transitionSec, setTransitionSec] = useState(settings.transition_sec ?? 0.5);
  const [burn, setBurn] = useState(settings.burn_subtitles ?? true);

  useEffect(() => {
    setResolution(settings.resolution ?? '1280x720');
    setFps(settings.fps ?? 24);
    setTransition(settings.transition ?? 'fade');
    setTransitionSec(settings.transition_sec ?? 0.5);
    setBurn(settings.burn_subtitles ?? true);
  }, [settings.resolution, settings.fps, settings.transition, settings.transition_sec, settings.burn_subtitles]);

  const saveSettings = () =>
    guard(async () => {
      await api.updateSettings({
        resolution,
        fps,
        transition,
        transition_sec: transitionSec,
        burn_subtitles: burn,
      });
      await refreshCatalog();
    }, 'Pengaturan render disimpan');

  // --- timeline ---------------------------------------------------------------
  const durations: number[] = edit.scene_durations ?? scenes.map((scene) => scene.spec.duration_sec);
  const overlap = Number(edit.transition_sec ?? 0);
  const starts: number[] =
    edit.starts ??
    durations.map((_, index) => durations.slice(0, index).reduce((sum, value) => sum + value, 0) - index * overlap);
  const total = Number(edit.duration_sec) || Math.max(1, durations.reduce((sum, value) => sum + value, 0) - overlap * Math.max(durations.length - 1, 0));

  const videoBlocks: Block[] = scenes.map((scene, index) => ({
    key: scene.id,
    start: starts[index] ?? 0,
    duration: durations[index] ?? scene.spec.duration_sec,
    label: `${index + 1}. ${scene.spec.title}`,
    tone: 'bg-indigo-600/80',
  }));

  const voiceBlocks: Block[] = [];
  const subtitleBlocks: Block[] = [];
  scenes.forEach((scene, index) => {
    let cursor = (starts[index] ?? 0) + 0.35;
    for (const asset of scene.assets?.voice ?? []) {
      const duration = Number(asset.meta?.duration ?? 1);
      const label = String(asset.meta?.text ?? '');
      voiceBlocks.push({
        key: asset.id,
        start: cursor,
        duration,
        label,
        tone: asset.meta?.role === 'character' ? 'bg-violet-600/80' : 'bg-sky-600/80',
      });
      subtitleBlocks.push({ key: `sub-${asset.id}`, start: cursor, duration, label, tone: 'bg-slate-600/80' });
      cursor += duration + 0.25;
    }
  });

  const sfxBlocks: Block[] = scenes
    .map((scene, index) => ({ scene, index }))
    .filter(({ scene }) => scene.assets?.sfx?.length)
    .map(({ scene, index }) => ({
      key: `sfx-${scene.id}`,
      start: starts[index] ?? 0,
      duration: durations[index] ?? scene.spec.duration_sec,
      label: (scene.assets.sfx[0].meta?.cues ?? []).join(', ') || 'SFX',
      tone: 'bg-amber-600/70',
    }));

  const musicBlocks: Block[] = scenes
    .map((scene, index) => ({ scene, index }))
    .filter(({ scene }) => scene.assets?.music?.length)
    .map(({ scene, index }) => ({
      key: `music-${scene.id}`,
      start: starts[index] ?? 0,
      duration: durations[index] ?? scene.spec.duration_sec,
      label: scene.spec.music_mood,
      tone: 'bg-emerald-600/70',
    }));

  const issues: Array<{ severity: string; stage: string; message: string; action?: string }> = qc.issues ?? [];
  const checks: Array<{ name: string; ok: boolean; detail: unknown }> = qc.checks ?? [];

  return (
    <div className="space-y-5">
      <Card
        title="Video Editor"
        subtitle="Gabungan klip, suara, SFX, musik, transisi, dan subtitle."
        actions={
          <>
            <StageActions stageKey="edit" label="Render (Edit)" />
            <StageActions stageKey="qc" label="Jalankan QC" />
            <StageActions stageKey="final" label="Finalisasi" />
          </>
        }
      >
        <div className="grid gap-4 lg:grid-cols-[1.5fr_1fr]">
          <div>
            {video ? (
              <>
                <AssetPreview asset={video} className="aspect-video w-full" />
                <div className="mt-1 flex items-center justify-between">
                  <AssetMeta asset={video} />
                  <span className="text-[11px] text-slate-500">
                    {video.kind === 'final' ? 'Video final' : 'Hasil edit'} · {formatBytes(video.size_bytes)}
                  </span>
                </div>
              </>
            ) : (
              <Empty title="Belum ada video" description="Jalankan tahap Edit untuk merender video." />
            )}
          </div>

          <div className="space-y-3">
            <p className="text-xs font-medium text-slate-400">Pengaturan render</p>
            <div className="grid grid-cols-2 gap-2">
              <Field label="Resolusi">
                <Select value={resolution} onChange={(event) => setResolution(event.target.value)}>
                  <option value="1280x720">1280x720</option>
                  <option value="1920x1080">1920x1080</option>
                  <option value="854x480">854x480</option>
                  <option value="640x360">640x360</option>
                </Select>
              </Field>
              <Field label="FPS">
                <Input type="number" min={12} max={60} value={fps} onChange={(event) => setFps(Number(event.target.value))} />
              </Field>
              <Field label="Transisi">
                <Select value={transition} onChange={(event) => setTransition(event.target.value)}>
                  {TRANSITIONS.map((item) => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Durasi transisi (dtk)">
                <Input type="number" min={0} max={2} step={0.1} value={transitionSec} onChange={(event) => setTransitionSec(Number(event.target.value))} />
              </Field>
            </div>
            <Toggle checked={burn} onChange={setBurn} label="Bakarkan subtitle ke video" />
            <Button size="sm" variant="secondary" icon={<Save className="h-3.5 w-3.5" />} onClick={saveSettings}>
              Simpan pengaturan
            </Button>
            {edit.duration_sec > 0 && (
              <p className="text-[11px] text-slate-500">
                Render terakhir: {edit.resolution}@{edit.fps} · transisi {edit.transition} · {formatDuration(edit.duration_sec)} ·{' '}
                {edit.subtitle_lines ?? 0} subtitle
              </p>
            )}
          </div>
        </div>
      </Card>

      <Card title="Timeline" subtitle={`Total ${formatDuration(total)}`}>
        {scenes.length === 0 ? (
          <Empty title="Belum ada scene" />
        ) : (
          <div className="space-y-2">
            <Track title="Video" blocks={videoBlocks} total={total} />
            <Track title="Suara" blocks={voiceBlocks} total={total} />
            <Track title="SFX" blocks={sfxBlocks} total={total} />
            <Track title="Musik" blocks={musicBlocks} total={total} />
            <Track title="Subtitle" blocks={subtitleBlocks} total={total} />
            <div className="grid grid-cols-[90px_1fr] gap-2">
              <span />
              <div className="flex justify-between text-[10px] text-slate-600">
                <span>0</span>
                <span>{formatDuration(total / 2)}</span>
                <span>{formatDuration(total)}</span>
              </div>
            </div>
          </div>
        )}
      </Card>

      <Card
        title="Quality Control"
        subtitle="Pemeriksaan otomatis terhadap hasil edit."
        actions={
          qc.passed !== undefined && (
            <Badge tone={qc.passed ? 'emerald' : 'red'}>
              {qc.passed ? 'Lolos' : 'Perlu perbaikan'} · skor {qc.score ?? 0}
            </Badge>
          )
        }
      >
        {qc.passed === undefined ? (
          <Empty title="Belum ada hasil QC" description="Jalankan tahap QC setelah render." />
        ) : (
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="space-y-2">
              <p className="text-xs font-medium text-slate-400">Temuan ({issues.length})</p>
              {issues.length === 0 ? (
                <p className="text-xs text-emerald-400">Tidak ada temuan.</p>
              ) : (
                issues.map((issue, index) => (
                  <div key={index} className="rounded-lg border border-slate-800 bg-slate-950 p-2.5 text-xs">
                    <div className="flex items-center gap-2">
                      <Badge tone={issue.severity === 'error' ? 'red' : issue.severity === 'warning' ? 'amber' : 'slate'}>
                        {issue.severity}
                      </Badge>
                      <span className="text-slate-500">{issue.stage}</span>
                    </div>
                    <p className="mt-1 text-slate-300">{issue.message}</p>
                    {issue.action && <p className="mt-1 text-[11px] text-indigo-300">Saran: {issue.action}</p>}
                  </div>
                ))
              )}
            </div>
            <div className="space-y-2">
              <p className="text-xs font-medium text-slate-400">Pemeriksaan</p>
              {checks.map((check, index) => (
                <div key={index} className="flex items-start gap-2 text-xs">
                  {check.ok ? (
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                  ) : (
                    <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
                  )}
                  <div>
                    <span className="text-slate-200">{check.name}</span>
                    <span className="ml-2 text-slate-500">
                      {typeof check.detail === 'string' ? check.detail : JSON.stringify(check.detail)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
