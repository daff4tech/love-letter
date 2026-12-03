/** Image Studio: gambar per scene, prompt, dan regenerasi. */

import { useEffect, useState } from 'react';
import { RefreshCw, Save } from 'lucide-react';

import { api } from '../api';
import { AssetMeta, AssetPreview } from '../components/AssetPreview';
import { StageActions } from '../components/StageActions';
import { Badge, Button, Card, Empty, Field, Input, Textarea } from '../components/ui';
import { currentAsset, patchScene } from '../lib/scenes';
import { useProject } from '../lib/useProject';
import { useApp } from '../store';
import type { Scene } from '../types';

function ImageCard({ scene, index }: { scene: Scene; index: number }) {
  const { guard, refreshCurrent } = useApp();
  const [prompt, setPrompt] = useState(scene.spec.image_prompt);
  const [negative, setNegative] = useState(scene.spec.negative_prompt);
  const [seed, setSeed] = useState(scene.spec.seed?.toString() ?? '');

  useEffect(() => {
    setPrompt(scene.spec.image_prompt);
    setNegative(scene.spec.negative_prompt);
    setSeed(scene.spec.seed?.toString() ?? '');
  }, [scene.id, scene.revision, scene.assets?.image?.[0]?.id]);

  const asset = currentAsset(scene, 'image');
  const dirty =
    prompt !== scene.spec.image_prompt ||
    negative !== scene.spec.negative_prompt ||
    seed !== (scene.spec.seed?.toString() ?? '');

  const savePrompt = () =>
    guard(async () => {
      await patchScene(scene.project_id, scene, {
        image_prompt: prompt,
        negative_prompt: negative,
        seed: seed ? Number(seed) : null,
      });
      await refreshCurrent();
    }, 'Prompt disimpan');

  const regenerate = () =>
    guard(async () => {
      await patchScene(scene.project_id, scene, {
        image_prompt: prompt,
        negative_prompt: negative,
        seed: seed ? Number(seed) : null,
      });
      const result = await api.regenerate(scene.project_id, scene.id, {
        stage: 'images',
        prompt,
        negative_prompt: negative,
        seed: seed ? Number(seed) : null,
        recompose: true,
      });
      await refreshCurrent();
      return result;
    }, 'Regenerasi gambar dijadwalkan');

  return (
    <Card
      title={`Scene ${index + 1} — ${scene.spec.title || 'Tanpa judul'}`}
      actions={
        <>
          {asset && asset.meta?.ai === false && <Badge tone="amber">Bukan AI</Badge>}
          {dirty && (
            <Button size="sm" variant="secondary" icon={<Save className="h-3.5 w-3.5" />} onClick={savePrompt}>
              Simpan prompt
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
              <AssetPreview asset={asset} className="aspect-video w-full bg-slate-950" />
              <AssetMeta asset={asset} />
            </>
          ) : (
            <div className="flex aspect-video items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-600">
              Belum ada gambar
            </div>
          )}
        </div>
        <div className="space-y-3">
          <Field label="Prompt gambar">
            <Textarea rows={4} value={prompt} onChange={(event) => setPrompt(event.target.value)} />
          </Field>
          <Field label="Negative prompt">
            <Input value={negative} onChange={(event) => setNegative(event.target.value)} />
          </Field>
          <Field label="Seed (kosong = acak)">
            <Input value={seed} onChange={(event) => setSeed(event.target.value)} placeholder="12345" />
          </Field>
          <p className="text-[11px] text-slate-500">
            Mengubah gambar akan menjalankan ulang animasi, edit, dan QC untuk scene ini.
          </p>
        </div>
      </div>
    </Card>
  );
}

export default function ImageStudio() {
  const { scenes, stageData } = useProject();
  const images = stageData('images');

  return (
    <div className="space-y-5">
      <Card
        title="Image Studio"
        subtitle={`Adapter: ${images.adapter || 'belum dijalankan'} · satu gambar per scene`}
        actions={<StageActions stageKey="images" label="Jalankan Gambar" />}
      />
      {scenes.length === 0 ? (
        <Empty title="Belum ada scene" description="Jalankan tahap Naskah terlebih dahulu." />
      ) : (
        <div className="space-y-4">
          {scenes.map((scene, index) => (
            <ImageCard key={scene.id} scene={scene} index={index} />
          ))}
        </div>
      )}
    </div>
  );
}
