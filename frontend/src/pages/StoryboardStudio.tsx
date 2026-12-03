/** Storyboard Studio: komposisi, sudut kamera, gerak, suasana, durasi, SFX, dan mood musik per scene. */

import { useEffect, useState } from 'react';
import { Save } from 'lucide-react';

import { StageActions } from '../components/StageActions';
import { Button, Card, Empty, Field, Input, Select, Textarea } from '../components/ui';
import { joinList, patchScene, splitList } from '../lib/scenes';
import { useProject } from '../lib/useProject';
import { useApp } from '../store';
import { MOODS, type Scene, type Shot } from '../types';

const SHOT_FIELDS: Array<{ key: keyof Shot; label: string }> = [
  { key: 'composition', label: 'Komposisi' },
  { key: 'angle', label: 'Sudut' },
  { key: 'movement', label: 'Gerak kamera' },
  { key: 'mood', label: 'Suasana' },
  { key: 'lighting', label: 'Pencahayaan' },
];

function StoryboardCard({ scene, index }: { scene: Scene; index: number }) {
  const { guard, refreshCurrent } = useApp();
  const [visual, setVisual] = useState(scene.spec.visual);
  const [shot, setShot] = useState<Shot>(scene.spec.shot);
  const [duration, setDuration] = useState(scene.spec.duration_sec);
  const [sfx, setSfx] = useState(joinList(scene.spec.sfx));
  const [ambience, setAmbience] = useState(scene.spec.ambience);
  const [mood, setMood] = useState(scene.spec.music_mood);

  useEffect(() => {
    setVisual(scene.spec.visual);
    setShot(scene.spec.shot);
    setDuration(scene.spec.duration_sec);
    setSfx(joinList(scene.spec.sfx));
    setAmbience(scene.spec.ambience);
    setMood(scene.spec.music_mood);
  }, [scene.id, scene.revision]);

  const dirty =
    visual !== scene.spec.visual ||
    JSON.stringify(shot) !== JSON.stringify(scene.spec.shot) ||
    duration !== scene.spec.duration_sec ||
    sfx !== joinList(scene.spec.sfx) ||
    ambience !== scene.spec.ambience ||
    mood !== scene.spec.music_mood;

  const save = () =>
    guard(async () => {
      await patchScene(scene.project_id, scene, {
        visual,
        shot,
        duration_sec: Math.max(1, Math.min(60, duration)),
        sfx: splitList(sfx),
        ambience,
        music_mood: mood,
      });
      await refreshCurrent();
    }, 'Storyboard disimpan');

  return (
    <Card
      title={`Scene ${index + 1} — ${scene.spec.title || 'Tanpa judul'}`}
      actions={
        dirty ? (
          <Button size="sm" icon={<Save className="h-3.5 w-3.5" />} onClick={save}>
            Simpan
          </Button>
        ) : undefined
      }
    >
      <div className="space-y-3">
        <Field label="Visual (apa yang dilihat kamera)">
          <Textarea rows={2} value={visual} onChange={(event) => setVisual(event.target.value)} />
        </Field>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {SHOT_FIELDS.map(({ key, label }) => (
            <Field key={key} label={label}>
              <Input value={shot[key] ?? ''} onChange={(event) => setShot({ ...shot, [key]: event.target.value })} />
            </Field>
          ))}
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Field label="Durasi (detik)">
            <Input type="number" min={1} max={60} step={0.5} value={duration} onChange={(event) => setDuration(Number(event.target.value))} />
          </Field>
          <Field label="SFX (koma)">
            <Input value={sfx} onChange={(event) => setSfx(event.target.value)} placeholder="rain, footsteps" />
          </Field>
          <Field label="Ambience">
            <Input value={ambience} onChange={(event) => setAmbience(event.target.value)} placeholder="city, night" />
          </Field>
          <Field label="Mood musik">
            <Select value={mood} onChange={(event) => setMood(event.target.value)}>
              {MOODS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </Select>
          </Field>
        </div>
      </div>
    </Card>
  );
}

export default function StoryboardStudio() {
  const { scenes, stageData } = useProject();
  const storyboard = stageData('storyboard');

  return (
    <div className="space-y-5">
      <Card
        title="Storyboard Studio"
        subtitle={`Gaya visual: ${storyboard.style || 'belum ditentukan'} · ${storyboard.aspect_ratio || '16:9'}`}
        actions={<StageActions stageKey="storyboard" label="Jalankan Storyboard" />}
      />
      {scenes.length === 0 ? (
        <Empty title="Belum ada scene" description="Jalankan tahap Naskah terlebih dahulu." />
      ) : (
        <div className="space-y-4">
          {scenes.map((scene, index) => (
            <StoryboardCard key={scene.id} scene={scene} index={index} />
          ))}
        </div>
      )}
    </div>
  );
}
