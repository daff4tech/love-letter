/** Audio Studio: pratinjau TTS, baris suara, SFX, musik, dan level. */

import { useEffect, useState } from 'react';
import { RefreshCw, Save, Volume2 } from 'lucide-react';

import { api } from '../api';
import { AssetMeta, AssetPreview } from '../components/AssetPreview';
import { StageActions } from '../components/StageActions';
import { Badge, Button, Card, Empty, Field, Input, Select, Textarea } from '../components/ui';
import { formatDuration } from '../lib/format';
import { useProject } from '../lib/useProject';
import { useApp } from '../store';
import type { Scene } from '../types';

function SceneAudioCard({ scene, index }: { scene: Scene; index: number }) {
  const { guard, refreshCurrent } = useApp();
  const voices = scene.assets?.voice ?? [];
  const sfx = scene.assets?.sfx?.[0];
  const music = scene.assets?.music?.[0];

  const regenerate = (stage: 'voice' | 'audio') =>
    guard(async () => {
      const result = await api.regenerate(scene.project_id, scene.id, { stage, recompose: true });
      await refreshCurrent();
      return result;
    }, `Regenerasi ${stage === 'voice' ? 'suara' : 'audio'} dijadwalkan`);

  return (
    <Card
      title={`Scene ${index + 1} — ${scene.spec.title || 'Tanpa judul'}`}
      subtitle={`Durasi rencana ${scene.spec.duration_sec} dtk · mood ${scene.spec.music_mood}`}
      actions={
        <>
          <Button size="sm" variant="secondary" icon={<RefreshCw className="h-3.5 w-3.5" />} onClick={() => regenerate('voice')}>
            Regenerasi suara
          </Button>
          <Button size="sm" variant="secondary" icon={<RefreshCw className="h-3.5 w-3.5" />} onClick={() => regenerate('audio')}>
            Regenerasi SFX/musik
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <div>
          <p className="mb-2 text-xs font-medium text-slate-400">Baris suara ({voices.length})</p>
          {voices.length === 0 ? (
            <p className="text-xs text-slate-600">Belum ada suara.</p>
          ) : (
            <div className="space-y-2">
              {voices.map((asset) => (
                <div key={asset.id} className="grid gap-2 rounded-lg border border-slate-800 bg-slate-950 p-2.5 md:grid-cols-[1fr_260px]">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <Badge tone={asset.meta?.role === 'character' ? 'violet' : 'indigo'}>
                        {asset.meta?.role === 'character' ? asset.meta?.character || 'Karakter' : 'Narator'}
                      </Badge>
                      <span className="text-[11px] text-slate-500">
                        speaker {asset.meta?.speaker ?? 0} · speed {asset.meta?.speed ?? 1} · {formatDuration(asset.meta?.duration)}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-300">{asset.meta?.text}</p>
                  </div>
                  <AssetPreview asset={asset} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="grid gap-3 md:grid-cols-2">
          <div className="rounded-lg border border-slate-800 bg-slate-950 p-2.5">
            <p className="mb-1 text-xs font-medium text-slate-400">SFX + ambience</p>
            {sfx ? (
              <>
                <AssetPreview asset={sfx} />
                <AssetMeta asset={sfx} />
                <p className="mt-1 text-[11px] text-slate-500">Cue: {(sfx.meta?.cues ?? []).join(', ') || '—'}</p>
              </>
            ) : (
              <p className="text-xs text-slate-600">Belum ada SFX.</p>
            )}
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950 p-2.5">
            <p className="mb-1 text-xs font-medium text-slate-400">Musik latar</p>
            {music ? (
              <>
                <AssetPreview asset={music} />
                <AssetMeta asset={music} />
                <p className="mt-1 text-[11px] text-slate-500">Mood: {music.meta?.mood ?? scene.spec.music_mood}</p>
              </>
            ) : (
              <p className="text-xs text-slate-600">Belum ada musik.</p>
            )}
          </div>
        </div>
      </div>
    </Card>
  );
}

export default function AudioStudio() {
  const { scenes, stageData } = useProject();
  const { settings, guard, refreshCatalog } = useApp();
  const voice = stageData('voice');
  const audio = stageData('audio');

  const [text, setText] = useState('Halo, ini pratinjau suara untuk D4-AI Studio.');
  const [speaker, setSpeaker] = useState(0);
  const [speed, setSpeed] = useState(1);
  const [lang, setLang] = useState(settings.tts_lang ?? 'id');
  const [preview, setPreview] = useState<{ url: string; duration: number; provider: string; model: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const [narratorSpeaker, setNarratorSpeaker] = useState(settings.narrator_speaker ?? 0);
  const [narratorSpeed, setNarratorSpeed] = useState(settings.narrator_speed ?? 1);
  const [musicGain, setMusicGain] = useState(settings.music_gain ?? 0.22);
  const [sfxGain, setSfxGain] = useState(settings.sfx_gain ?? 0.55);

  useEffect(() => {
    setNarratorSpeaker(settings.narrator_speaker ?? 0);
    setNarratorSpeed(settings.narrator_speed ?? 1);
    setMusicGain(settings.music_gain ?? 0.22);
    setSfxGain(settings.sfx_gain ?? 0.55);
    setLang(settings.tts_lang ?? 'id');
  }, [settings.narrator_speaker, settings.narrator_speed, settings.music_gain, settings.sfx_gain, settings.tts_lang]);

  const runPreview = async () => {
    setBusy(true);
    const result = await guard(() => api.ttsPreview({ text, speaker, speed, lang }));
    setBusy(false);
    if (result) setPreview(result);
  };

  const saveSettings = () =>
    guard(async () => {
      await api.updateSettings({
        narrator_speaker: narratorSpeaker,
        narrator_speed: narratorSpeed,
        tts_lang: lang,
        music_gain: musicGain,
        sfx_gain: sfxGain,
      });
      await refreshCatalog();
    }, 'Pengaturan audio disimpan');

  return (
    <div className="space-y-5">
      <Card
        title="Audio Studio"
        subtitle={`TTS: ${voice.adapter || 'belum dijalankan'} · SFX: ${audio.adapters?.sfx ?? '—'} · Musik: ${audio.adapters?.music ?? '—'}`}
        actions={
          <>
            <StageActions stageKey="voice" label="Jalankan Suara" />
            <StageActions stageKey="audio" label="Jalankan Audio" />
          </>
        }
      >
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-3">
            <p className="text-xs font-medium text-slate-400">Pratinjau TTS</p>
            <Textarea rows={3} value={text} onChange={(event) => setText(event.target.value)} />
            <div className="grid grid-cols-3 gap-2">
              <Field label="Speaker">
                <Input type="number" min={0} max={20} value={speaker} onChange={(event) => setSpeaker(Number(event.target.value))} />
              </Field>
              <Field label="Speed">
                <Input type="number" step={0.05} min={0.5} max={2} value={speed} onChange={(event) => setSpeed(Number(event.target.value))} />
              </Field>
              <Field label="Bahasa">
                <Select value={lang} onChange={(event) => setLang(event.target.value)}>
                  <option value="id">Indonesia</option>
                  <option value="en">English</option>
                </Select>
              </Field>
            </div>
            <Button size="sm" loading={busy} icon={<Volume2 className="h-3.5 w-3.5" />} onClick={() => void runPreview()}>
              Buat pratinjau
            </Button>
            {preview && (
              <div className="space-y-1">
                <audio src={preview.url} controls className="w-full" />
                <p className="text-[11px] text-slate-500">
                  {preview.provider}/{preview.model} · {formatDuration(preview.duration)}
                </p>
              </div>
            )}
          </div>

          <div className="space-y-3">
            <p className="text-xs font-medium text-slate-400">Pengaturan narator dan level</p>
            <div className="grid grid-cols-2 gap-2">
              <Field label="Speaker narator">
                <Input type="number" min={0} max={20} value={narratorSpeaker} onChange={(event) => setNarratorSpeaker(Number(event.target.value))} />
              </Field>
              <Field label="Speed narator">
                <Input type="number" step={0.05} min={0.5} max={2} value={narratorSpeed} onChange={(event) => setNarratorSpeed(Number(event.target.value))} />
              </Field>
              <Field label={`Musik (${musicGain.toFixed(2)})`}>
                <Input type="range" min={0} max={1} step={0.01} value={musicGain} onChange={(event) => setMusicGain(Number(event.target.value))} />
              </Field>
              <Field label={`SFX (${sfxGain.toFixed(2)})`}>
                <Input type="range" min={0} max={1} step={0.01} value={sfxGain} onChange={(event) => setSfxGain(Number(event.target.value))} />
              </Field>
            </div>
            <Button size="sm" variant="secondary" icon={<Save className="h-3.5 w-3.5" />} onClick={saveSettings}>
              Simpan pengaturan
            </Button>
            <p className="text-[11px] text-slate-500">
              Musik otomatis meredup (ducking) ketika narator atau karakter berbicara.
            </p>
          </div>
        </div>
      </Card>

      {scenes.length === 0 ? (
        <Empty title="Belum ada scene" description="Jalankan tahap Naskah terlebih dahulu." />
      ) : (
        <div className="space-y-4">
          {scenes.map((scene, index) => (
            <SceneAudioCard key={scene.id} scene={scene} index={index} />
          ))}
        </div>
      )}
    </div>
  );
}
