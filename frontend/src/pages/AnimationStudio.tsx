/** Animation Studio: klip per scene, prompt gerak, kamera, dan durasi. */

import { useEffect, useState } from 'react';
import { RefreshCw, Save } from 'lucide-react';

import { api } from '../api';
import { AssetMeta, AssetPreview } from '../components/AssetPreview';
import { StageActions } from '../components/StageActions';
import { Badge, Button, Card, Empty, Field, Input, Select, Textarea } from '../components/ui';
import { currentAsset, patchScene } from '../lib/scenes';
import { useProject } from '../lib/useProject';
import { useApp } from '../store';
import { CAMERA_DIRECTIONS, type CameraMove, type Scene } from '../types';

function AnimationCard({ scene, index }: { scene: Scene; index: number }) {
  const { guard, refreshCurrent } = useApp();
  const [prompt, setPrompt] = useState(scene.spec.animation_prompt);
  const [direction, setDirection] = useState<CameraMove['direction']>(scene.spec.camera.direction);
  const [strength, setStrength] = useState(scene.spec.camera.strength);
  const [duration, setDuration] = useState(scene.spec.duration_sec);

  useEffect(() => {
    setPrompt(scene.spec.animation_prompt);
    setDirection(scene.spec.camera.direction);
    setStrength(scene.spec.camera.strength);
    setDuration(scene.spec.duration_sec);
  }, [scene.id, scene.revision, scene.assets?.clip?.[0]?.id]);

  const asset = currentAsset(scene, 'clip');
  const dirty =
    prompt !== scene.spec.animation_prompt ||
    direction !== scene.spec.camera.direction ||
    strength !== scene.spec.camera.strength ||
    duration !== scene.spec.duration_sec;

  const buildPatch = () => ({
    animation_prompt: prompt,
    camera: { ...scene.spec.camera, direction, strength },
    duration_sec: Math.max(1, Math.min(60, duration)),
  });

  const save = () =>
    guard(async () => {
      await patchScene(scene.project_id, scene, buildPatch());
      await refreshCurrent();
    }, 'Rencana animasi disimpan');

  const regenerate = () =>
    guard(async () => {
      await patchScene(scene.project_id, scene, buildPatch());
      const result = await api.regenerate(scene.project_id, scene.id, {
        stage: 'animation',
        animation_prompt: prompt,
        duration_sec: Math.max(1, Math.min(60, duration)),
        recompose: true,
      });
      await refreshCurrent();
      return result;
    }, 'Regenerasi klip dijadwalkan');

  return (
    <Card
      title={`Scene ${index + 1} — ${scene.spec.title || 'Tanpa judul'}`}
      actions={
        <>
          {asset && asset.meta?.ai === false && <Badge tone="amber">Animasi kamera (bukan AI)</Badge>}
          {dirty && (
            <Button size="sm" variant="secondary" icon={<Save className="h-3.5 w-3.5" />} onClick={save}>
              Simpan
            </Button>
          )}
          <Button size="sm" icon={<RefreshCw className="h-3.5 w-3.5" />} onClick={regenerate}>
            Regenerasi
          </Button>
        </>
      }
    >
      <div className="grid gap-4 lg:grid-cols-[1.2fr_1fr]">
        <div>
          {asset ? (
            <>
              <AssetPreview asset={asset} className="aspect-video w-full" />
              <AssetMeta asset={asset} />
            </>
          ) : (
            <div className="flex aspect-video items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-600">
              Belum ada klip
            </div>
          )}
        </div>
        <div className="space-y-3">
          <Field label="Prompt gerak (untuk model I2V)">
            <Textarea rows={3} value={prompt} onChange={(event) => setPrompt(event.target.value)} />
          </Field>
          <div className="grid gap-3 sm:grid-cols-3">
            <Field label="Arah kamera">
              <Select value={direction} onChange={(event) => setDirection(event.target.value as CameraMove['direction'])}>
                {CAMERA_DIRECTIONS.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label={`Kekuatan (${strength.toFixed(2)})`}>
              <Input
                type="range"
                min={0.03}
                max={0.35}
                step={0.01}
                value={strength}
                onChange={(event) => setStrength(Number(event.target.value))}
              />
            </Field>
            <Field label="Durasi (detik)">
              <Input type="number" min={1} max={60} step={0.5} value={duration} onChange={(event) => setDuration(Number(event.target.value))} />
            </Field>
          </div>
          <p className="text-[11px] text-slate-500">
            Arah dan kekuatan kamera dipakai oleh adapter Ken Burns; prompt gerak dipakai oleh model video AI.
          </p>
        </div>
      </div>
    </Card>
  );
}

export default function AnimationStudio() {
  const { scenes, stageData } = useProject();
  const animation = stageData('animation');

  return (
    <div className="space-y-5">
      <Card
        title="Animation Studio"
        subtitle={`Adapter: ${animation.adapter || 'belum dijalankan'} · satu klip per scene`}
        actions={<StageActions stageKey="animation" label="Jalankan Animasi" />}
      />
      {scenes.length === 0 ? (
        <Empty title="Belum ada scene" description="Jalankan tahap Naskah dan Gambar terlebih dahulu." />
      ) : (
        <div className="space-y-4">
          {scenes.map((scene, index) => (
            <AnimationCard key={scene.id} scene={scene} index={index} />
          ))}
        </div>
      )}
    </div>
  );
}
