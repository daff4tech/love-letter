/** API Manager: provider, kunci API (tersimpan terenkripsi di backend), uji koneksi, dan mode operasi. */

import { useEffect, useState } from 'react';
import { ExternalLink, KeyRound, PlugZap, Trash2 } from 'lucide-react';

import { api } from '../api';
import { Badge, Button, Card, Field, Input } from '../components/ui';
import { useApp } from '../store';
import type { Mode, Provider } from '../types';

function ProviderCard({ provider }: { provider: Provider }) {
  const { guard, refreshCatalog } = useApp();
  const [apiKey, setApiKey] = useState('');
  const [baseUrl, setBaseUrl] = useState(provider.base_url);
  const [result, setResult] = useState<{ ok: boolean; detail: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const save = () =>
    guard(async () => {
      await api.setProviderKey(provider.key, apiKey, baseUrl !== provider.base_url ? baseUrl : undefined);
      setApiKey('');
      await refreshCatalog();
    }, `Kunci ${provider.name} disimpan`);

  const remove = () =>
    guard(async () => {
      await api.deleteProviderKey(provider.key);
      await refreshCatalog();
    }, `Kunci ${provider.name} dihapus`);

  const test = async () => {
    setBusy(true);
    const response = await guard(() => api.testProvider(provider.key));
    setBusy(false);
    if (response) {
      setResult({
        ok: response.ok,
        detail: response.results.length
          ? response.results.map((item) => `${item.name}: ${item.detail}`).join(' · ')
          : 'Tidak ada model yang memakai provider ini.',
      });
    }
  };

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="text-sm font-semibold text-slate-100">{provider.name}</p>
          <p className="text-[11px] text-slate-500">
            {provider.key} · {provider.categories.join(', ')}
          </p>
        </div>
        <div className="flex items-center gap-1.5">
          {provider.is_default && <Badge tone="indigo">Dipakai default</Badge>}
          <Badge tone={provider.configured ? 'emerald' : provider.requires_key ? 'amber' : 'slate'}>
            {provider.configured ? `Terkonfigurasi · ${provider.hint}` : provider.requires_key ? 'Butuh API key' : 'Tanpa key'}
          </Badge>
          <Badge tone={provider.tested ? 'emerald' : 'slate'}>{provider.tested ? 'Teruji' : 'Belum teruji'}</Badge>
        </div>
      </div>

      {provider.free_tier_note && <p className="mt-2 text-xs text-slate-400">Batas: {provider.free_tier_note}</p>}
      {provider.notes && <p className="mt-1 text-xs text-slate-500">{provider.notes}</p>}

      {provider.requires_key && (
        <div className="mt-3 grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
          <Field label="API key">
            <Input
              type="password"
              value={apiKey}
              onChange={(event) => setApiKey(event.target.value)}
              placeholder={provider.configured ? 'Ganti key…' : 'Tempel API key'}
              autoComplete="off"
            />
          </Field>
          <Field label="Base URL">
            <Input value={baseUrl} onChange={(event) => setBaseUrl(event.target.value)} />
          </Field>
          <div className="flex items-end gap-2">
            <Button size="sm" icon={<KeyRound className="h-3.5 w-3.5" />} disabled={apiKey.length < 4} onClick={save}>
              Simpan
            </Button>
            {provider.configured && (
              <Button size="sm" variant="ghost" icon={<Trash2 className="h-3.5 w-3.5" />} onClick={remove} className="text-red-400" />
            )}
          </div>
        </div>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Button size="sm" variant="secondary" loading={busy} icon={<PlugZap className="h-3.5 w-3.5" />} onClick={() => void test()}>
          Uji koneksi
        </Button>
        {provider.docs_url && (
          <a href={provider.docs_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-indigo-400 hover:underline">
            Dokumentasi
            <ExternalLink className="h-3 w-3" />
          </a>
        )}
        {provider.key_url && (
          <a href={provider.key_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-indigo-400 hover:underline">
            Ambil key
            <ExternalLink className="h-3 w-3" />
          </a>
        )}
      </div>
      {result && <p className={`mt-2 text-xs ${result.ok ? 'text-emerald-300' : 'text-red-300'}`}>{result.detail}</p>}
    </div>
  );
}

export default function ApiManager() {
  const { providers, settings, refreshCatalog, guard } = useApp();
  const [mode, setMode] = useState<Mode>(settings.mode ?? 'local');

  useEffect(() => setMode(settings.mode ?? 'local'), [settings.mode]);

  const changeMode = (next: Mode) => {
    setMode(next);
    void guard(async () => {
      await api.updateSettings({ mode: next });
      await refreshCatalog();
    }, `Mode diubah ke ${next}`);
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-lg font-semibold text-slate-100">API Manager</h1>
        <p className="text-xs text-slate-400">
          Kunci API disimpan terenkripsi di backend dan tidak pernah dikirim kembali ke browser.
        </p>
      </div>

      <Card title="Mode operasi" subtitle="Menentukan adapter default per kategori.">
        <div className="grid gap-3 sm:grid-cols-3">
          {(
            [
              ['local', 'Local AI', 'Semua tahap memakai model lokal dan prosedural. Tanpa API key.'],
              ['free_cloud', 'Free Cloud', 'Semua tahap memakai adapter cloud free tier.'],
              ['hybrid', 'Hybrid', 'Pakai lokal bila tersedia; jatuh ke cloud bila adapter lokal tidak sehat.'],
            ] as const
          ).map(([value, title, description]) => (
            <button
              key={value}
              onClick={() => changeMode(value)}
              className={`rounded-lg border p-3 text-left transition ${
                mode === value ? 'border-indigo-500 bg-indigo-600/10' : 'border-slate-800 bg-slate-950 hover:border-slate-700'
              }`}
            >
              <p className="text-sm font-semibold text-slate-100">{title}</p>
              <p className="mt-1 text-xs text-slate-400">{description}</p>
            </button>
          ))}
        </div>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <Field label="Default lokal (JSON kategori → model)">
            <pre className="overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-2 text-[11px] text-slate-400">
              {JSON.stringify(settings.defaults ?? {}, null, 2)}
            </pre>
          </Field>
          <Field label="Default Free Cloud">
            <pre className="overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-2 text-[11px] text-slate-400">
              {JSON.stringify(settings.cloud_defaults ?? {}, null, 2)}
            </pre>
          </Field>
        </div>
        <p className="mt-2 text-[11px] text-slate-500">Ubah default per kategori di Model Library.</p>
      </Card>

      <Card title="Provider" subtitle={`${providers.length} provider terdaftar`}>
        <div className="space-y-3">
          {providers.map((provider) => (
            <ProviderCard key={provider.key} provider={provider} />
          ))}
        </div>
      </Card>

      <Card title="Model ID untuk adapter cloud" subtitle="ID model spesifik yang dipakai adapter cloud.">
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(settings.model_ids ?? {}).map(([key, value]) => (
            <Field key={key} label={key}>
              <Input
                value={String(value ?? '')}
                onChange={(event) =>
                  useApp.setState((state) => ({
                    settings: { ...state.settings, model_ids: { ...(state.settings.model_ids ?? {}), [key]: event.target.value } },
                  }))
                }
                onBlur={() =>
                  void guard(async () => {
                    await api.updateSettings({ model_ids: useApp.getState().settings.model_ids });
                    await refreshCatalog();
                  }, 'Model ID disimpan')
                }
              />
            </Field>
          ))}
        </div>
      </Card>
    </div>
  );
}
