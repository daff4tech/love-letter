/** Story Studio: ide, riset, dan naskah (scene, narasi, dialog). */

import { useEffect, useState } from 'react';
import { ArrowDown, ArrowUp, Plus, Save, Trash2 } from 'lucide-react';

import { api } from '../api';
import { StageActions } from '../components/StageActions';
import { Button, Card, Empty, Field, Input, Textarea } from '../components/ui';
import { joinList, patchScene, splitList } from '../lib/scenes';
import { useProject } from '../lib/useProject';
import { useApp } from '../store';
import type { DialogueLine, Scene } from '../types';

function SceneScriptCard({ scene, index, total }: { scene: Scene; index: number; total: number }) {
  const { guard, refreshCurrent } = useApp();
  const [title, setTitle] = useState(scene.spec.title);
  const [narration, setNarration] = useState(scene.spec.narration);
  const [dialogue, setDialogue] = useState<DialogueLine[]>(scene.spec.dialogue);

  useEffect(() => {
    setTitle(scene.spec.title);
    setNarration(scene.spec.narration);
    setDialogue(scene.spec.dialogue);
  }, [scene.id, scene.revision]);

  const dirty =
    title !== scene.spec.title ||
    narration !== scene.spec.narration ||
    JSON.stringify(dialogue) !== JSON.stringify(scene.spec.dialogue);

  const save = () =>
    guard(async () => {
      await patchScene(scene.project_id, scene, { title, narration, dialogue });
      await refreshCurrent();
    }, 'Scene disimpan');

  const move = (direction: -1 | 1) =>
    guard(async () => {
      const ids = useApp.getState().project?.scenes.map((item) => item.id) ?? [];
      const target = index + direction;
      if (target < 0 || target >= ids.length) return;
      const next = [...ids];
      [next[index], next[target]] = [next[target], next[index]];
      await api.reorderScenes(scene.project_id, next);
      await refreshCurrent();
    });

  const remove = () => {
    if (!window.confirm(`Hapus scene "${scene.spec.title || index + 1}"?`)) return;
    void guard(async () => {
      await api.deleteScene(scene.project_id, scene.id);
      await refreshCurrent();
    }, 'Scene dihapus');
  };

  const setLine = (lineIndex: number, patch: Partial<DialogueLine>) => {
    setDialogue((current) =>
      current.map((line, position) => (position === lineIndex ? { ...line, ...patch } : line)),
    );
  };

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-semibold text-slate-500">Scene {index + 1}</span>
        <Input
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="Judul scene"
          className="max-w-xs"
        />
        <div className="ml-auto flex items-center gap-1">
          <Button variant="ghost" size="sm" icon={<ArrowUp className="h-3.5 w-3.5" />} disabled={index === 0} onClick={() => void move(-1)} />
          <Button variant="ghost" size="sm" icon={<ArrowDown className="h-3.5 w-3.5" />} disabled={index === total - 1} onClick={() => void move(1)} />
          <Button variant="ghost" size="sm" icon={<Trash2 className="h-3.5 w-3.5" />} onClick={remove} className="text-red-400" />
        </div>
      </div>

      <Field label="Narasi" className="mt-3">
        <Textarea rows={3} value={narration} onChange={(event) => setNarration(event.target.value)} />
      </Field>

      <div className="mt-3 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-slate-400">Dialog</span>
          <Button
            variant="ghost"
            size="sm"
            icon={<Plus className="h-3.5 w-3.5" />}
            onClick={() => setDialogue((current) => [...current, { character: '', line: '' }])}
          >
            Tambah dialog
          </Button>
        </div>
        {dialogue.map((line, lineIndex) => (
          <div key={lineIndex} className="flex gap-2">
            <Input
              value={line.character}
              onChange={(event) => setLine(lineIndex, { character: event.target.value })}
              placeholder="Karakter"
              className="w-40 shrink-0"
            />
            <Input
              value={line.line}
              onChange={(event) => setLine(lineIndex, { line: event.target.value })}
              placeholder="Kalimat dialog"
            />
            <Button
              variant="ghost"
              size="sm"
              icon={<Trash2 className="h-3.5 w-3.5" />}
              onClick={() => setDialogue((current) => current.filter((_, position) => position !== lineIndex))}
              className="text-red-400"
            />
          </div>
        ))}
      </div>

      {dirty && (
        <div className="mt-3 flex justify-end">
          <Button size="sm" icon={<Save className="h-3.5 w-3.5" />} onClick={save}>
            Simpan scene
          </Button>
        </div>
      )}
    </div>
  );
}

export default function StoryStudio() {
  const { project, scenes, stageData } = useProject();
  const { guard, refreshCurrent } = useApp();
  const research = stageData('research');
  const script = stageData('script');

  const [idea, setIdea] = useState(project.idea);
  const [researchDraft, setResearchDraft] = useState<Record<string, any>>(research);
  const [title, setTitle] = useState(script.title ?? '');
  const [logline, setLogline] = useState(script.logline ?? '');

  useEffect(() => setIdea(project.idea), [project.idea]);
  useEffect(() => setResearchDraft(research), [JSON.stringify(research)]);
  useEffect(() => {
    setTitle(script.title ?? '');
    setLogline(script.logline ?? '');
  }, [script.title, script.logline]);

  const saveIdea = () =>
    guard(async () => {
      await api.updateProject(project.id, { idea });
      await refreshCurrent();
    }, 'Ide disimpan');

  const saveResearch = () =>
    guard(async () => {
      await api.updateStageData(project.id, 'research', researchDraft, 'Edit manual di Story Studio');
      await refreshCurrent();
    }, 'Riset disimpan');

  const saveScriptMeta = () =>
    guard(async () => {
      await api.updateStageData(project.id, 'script', { ...script, title, logline }, 'Edit manual di Story Studio');
      await refreshCurrent();
    }, 'Judul naskah disimpan');

  const addScene = () =>
    guard(async () => {
      await api.createScene(project.id, {
        title: `Scene ${scenes.length + 1}`,
        narration: '',
        duration_sec: 5,
      });
      await refreshCurrent();
    }, 'Scene ditambahkan');

  const ideaDirty = idea !== project.idea;
  const researchDirty = JSON.stringify(researchDraft) !== JSON.stringify(research);

  return (
    <div className="space-y-5">
      <Card title="1. Ide" subtitle="Ide singkat adalah bahan untuk seluruh tahap berikutnya.">
        <Textarea rows={3} value={idea} onChange={(event) => setIdea(event.target.value)} placeholder="Tulis ide cerita…" />
        {ideaDirty && (
          <div className="mt-2 flex justify-end">
            <Button size="sm" icon={<Save className="h-3.5 w-3.5" />} onClick={saveIdea}>
              Simpan ide
            </Button>
          </div>
        )}
      </Card>

      <Card title="2. Riset" subtitle="Konsep, logline, genre, audiens, tone, dan gaya visual." actions={<StageActions stageKey="research" label="Jalankan Riset" />}>
        {Object.keys(research).length === 0 ? (
          <Empty title="Belum ada riset" description="Jalankan tahap Riset untuk mengisi bagian ini." />
        ) : (
          <div className="space-y-3">
            <div className="grid gap-3 lg:grid-cols-2">
              <Field label="Konsep">
                <Textarea rows={3} value={researchDraft.concept ?? ''} onChange={(event) => setResearchDraft({ ...researchDraft, concept: event.target.value })} />
              </Field>
              <Field label="Logline">
                <Textarea rows={3} value={researchDraft.logline ?? ''} onChange={(event) => setResearchDraft({ ...researchDraft, logline: event.target.value })} />
              </Field>
            </div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {(['genre', 'audience', 'tone', 'visual_style'] as const).map((key) => (
                <Field key={key} label={key.replace('_', ' ')}>
                  <Input value={researchDraft[key] ?? ''} onChange={(event) => setResearchDraft({ ...researchDraft, [key]: event.target.value })} />
                </Field>
              ))}
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              {(['appeal', 'themes', 'risks'] as const).map((key) => (
                <Field key={key} label={`${key} (pisahkan koma)`}>
                  <Input
                    value={joinList(researchDraft[key])}
                    onChange={(event) => setResearchDraft({ ...researchDraft, [key]: splitList(event.target.value) })}
                  />
                </Field>
              ))}
            </div>
            {researchDirty && (
              <div className="flex justify-end">
                <Button size="sm" icon={<Save className="h-3.5 w-3.5" />} onClick={saveResearch}>
                  Simpan riset
                </Button>
              </div>
            )}
          </div>
        )}
      </Card>

      <Card
        title="3. Naskah"
        subtitle="Judul, logline, dan daftar scene (narasi + dialog)."
        actions={
          <>
            <StageActions stageKey="script" label="Jalankan Naskah" />
            <Button size="sm" variant="secondary" icon={<Plus className="h-3.5 w-3.5" />} onClick={addScene}>
              Tambah scene
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Judul">
              <Input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Judul cerita" />
            </Field>
            <Field label="Logline">
              <Input value={logline} onChange={(event) => setLogline(event.target.value)} placeholder="Satu kalimat inti cerita" />
            </Field>
          </div>
          {(title !== (script.title ?? '') || logline !== (script.logline ?? '')) && (
            <div className="flex justify-end">
              <Button size="sm" icon={<Save className="h-3.5 w-3.5" />} onClick={saveScriptMeta}>
                Simpan judul
              </Button>
            </div>
          )}

          {scenes.length === 0 ? (
            <Empty title="Belum ada scene" description="Jalankan tahap Naskah atau tambahkan scene secara manual." />
          ) : (
            <div className="space-y-3">
              {scenes.map((scene, index) => (
                <SceneScriptCard key={scene.id} scene={scene} index={index} total={scenes.length} />
              ))}
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
