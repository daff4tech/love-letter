/** Character Studio: sheet karakter, token konsistensi, dan gambar referensi. */

import { useEffect, useState } from 'react';
import { Save, Trash2, Users } from 'lucide-react';

import { api } from '../api';
import { AssetPreview } from '../components/AssetPreview';
import { JsonEditor } from '../components/JsonEditor';
import { StageActions } from '../components/StageActions';
import { Badge, Button, Card, Empty, Field, Input } from '../components/ui';
import { joinList, splitList } from '../lib/scenes';
import { useProject } from '../lib/useProject';
import { useApp } from '../store';
import type { Character } from '../types';

function CharacterCard({ character }: { character: Character }) {
  const { guard, refreshCurrent } = useApp();
  const [draft, setDraft] = useState<Record<string, any>>(character.spec);
  const [editing, setEditing] = useState(false);

  useEffect(() => setDraft(character.spec), [character.id, character.revision]);

  const save = () =>
    guard(async () => {
      const projectId = useApp.getState().project?.project.id;
      if (!projectId) return;
      await api.updateCharacter(projectId, character.id, draft);
      await refreshCurrent();
      setEditing(false);
    }, 'Karakter disimpan');

  const remove = () => {
    if (!window.confirm(`Hapus karakter "${character.name}"?`)) return;
    void guard(async () => {
      const projectId = useApp.getState().project?.project.id;
      if (!projectId) return;
      await api.deleteCharacter(projectId, character.id);
      await refreshCurrent();
    }, 'Karakter dihapus');
  };

  const spec = character.spec ?? {};
  const reference = character.references[0];
  const list = (key: string) => (Array.isArray(spec[key]) ? (spec[key] as string[]) : []);

  return (
    <Card
      title={character.name}
      subtitle={spec.role || '—'}
      actions={
        <>
          <Badge tone="slate">revisi {character.revision}</Badge>
          <Button size="sm" variant="ghost" onClick={() => setEditing((value) => !value)}>
            {editing ? 'Tutup editor' : 'Edit'}
          </Button>
          <Button size="sm" variant="ghost" icon={<Trash2 className="h-3.5 w-3.5" />} onClick={remove} className="text-red-400" />
        </>
      }
    >
      <div className="grid gap-4 md:grid-cols-[200px_1fr]">
        <div>
          {reference ? (
            <AssetPreview asset={reference} className="aspect-square w-full" />
          ) : (
            <div className="flex aspect-square items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-600">
              Belum ada referensi
            </div>
          )}
        </div>
        <div className="space-y-3 text-sm">
          {editing ? (
            <>
              <Field label="Nama">
                <Input value={draft.name ?? ''} onChange={(event) => setDraft({ ...draft, name: event.target.value })} />
              </Field>
              <Field label="Deskripsi">
                <Input value={draft.description ?? ''} onChange={(event) => setDraft({ ...draft, description: event.target.value })} />
              </Field>
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label="Ciri visual (koma)">
                  <Input value={joinList(draft.visual_traits)} onChange={(event) => setDraft({ ...draft, visual_traits: splitList(event.target.value) })} />
                </Field>
                <Field label="Warna (koma)">
                  <Input value={joinList(draft.colors)} onChange={(event) => setDraft({ ...draft, colors: splitList(event.target.value) })} />
                </Field>
                <Field label="Token konsistensi (koma)">
                  <Input value={joinList(draft.consistency_tokens)} onChange={(event) => setDraft({ ...draft, consistency_tokens: splitList(event.target.value) })} />
                </Field>
                <div className="grid grid-cols-2 gap-2">
                  <Field label="Speaker">
                    <Input type="number" min={0} max={20} value={draft.voice_speaker ?? 0} onChange={(event) => setDraft({ ...draft, voice_speaker: Number(event.target.value) })} />
                  </Field>
                  <Field label="Speed">
                    <Input type="number" step={0.05} min={0.7} max={1.4} value={draft.voice_speed ?? 1} onChange={(event) => setDraft({ ...draft, voice_speed: Number(event.target.value) })} />
                  </Field>
                </div>
              </div>
              <Field label="Spec lengkap (JSON)">
                <JsonEditor value={draft} onChange={setDraft} rows={8} />
              </Field>
              <div className="flex justify-end">
                <Button size="sm" icon={<Save className="h-3.5 w-3.5" />} onClick={save}>
                  Simpan
                </Button>
              </div>
            </>
          ) : (
            <>
              <p className="text-slate-300">{spec.description || '—'}</p>
              <div className="space-y-1.5 text-xs">
                <p>
                  <span className="text-slate-500">Ciri visual: </span>
                  <span className="text-slate-300">{list('visual_traits').join(', ') || '—'}</span>
                </p>
                <p>
                  <span className="text-slate-500">Warna: </span>
                  <span className="text-slate-300">{list('colors').join(', ') || '—'}</span>
                </p>
                <p>
                  <span className="text-slate-500">Token konsistensi: </span>
                  <span className="text-indigo-300">{list('consistency_tokens').join(', ') || '—'}</span>
                </p>
                <p>
                  <span className="text-slate-500">Suara: </span>
                  <span className="text-slate-300">
                    speaker {spec.voice_speaker ?? 0} · speed {spec.voice_speed ?? 1}
                  </span>
                </p>
              </div>
              {reference && (
                <p className="text-[11px] text-slate-500">
                  Referensi: {reference.provider}
                  {reference.model ? `/${reference.model}` : ''}
                  {reference.meta?.ai === false ? ' · bukan AI' : ''}
                </p>
              )}
            </>
          )}
        </div>
      </div>
    </Card>
  );
}

export default function CharacterStudio() {
  const { characters } = useProject();

  return (
    <div className="space-y-5">
      <Card
        title="Character Studio"
        subtitle="Karakter dirancang oleh Character Designer; token konsistensi dipakai di setiap prompt gambar."
        actions={<StageActions stageKey="characters" label="Jalankan Karakter" />}
      />
      {characters.length === 0 ? (
        <Empty
          icon={<Users className="h-8 w-8" />}
          title="Belum ada karakter"
          description="Jalankan tahap Karakter setelah naskah tersedia."
        />
      ) : (
        <div className="space-y-4">
          {characters.map((character) => (
            <CharacterCard key={character.id} character={character} />
          ))}
        </div>
      )}
    </div>
  );
}
