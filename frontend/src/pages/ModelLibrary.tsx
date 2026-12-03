/** Model Library: katalog model per kategori, status, uji koneksi, dan pemilihan default. */

import { useEffect, useMemo, useState } from 'react';
import { ExternalLink, RefreshCw, Search, Star } from 'lucide-react';

import { api } from '../api';
import { Badge, Button, Card, Dot, Empty, Input } from '../components/ui';
import { modelStatusTone } from '../lib/format';
import { useApp } from '../store';
import { CATEGORIES, CATEGORY_LABELS, type ModelEntry } from '../types';

export default function ModelLibrary() {
  const { models, modelHealth, settings, refreshCatalog, refreshModelsHealth, guard } = useApp();
  const [category, setCategory] = useState('all');
  const [query, setQuery] = useState('');
  const [testing, setTesting] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);

  useEffect(() => {
    setChecking(true);
    void refreshModelsHealth().finally(() => setChecking(false));
  }, []);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return models.filter((model) => {
      if (category !== 'all' && model.category !== category) return false;
      if (!needle) return true;
      return `${model.name} ${model.key} ${model.provider} ${model.notes}`.toLowerCase().includes(needle);
    });
  }, [models, category, query]);

  const groups = CATEGORIES.map((key) => ({
    key,
    items: filtered.filter((model) => model.category === key),
  })).filter((group) => group.items.length > 0);

  const test = async (key: string) => {
    setTesting(key);
    await guard(async () => {
      const health = await api.testModel(key);
      useApp.setState((state) => ({ modelHealth: { ...state.modelHealth, [key]: health } }));
      return health;
    });
    setTesting(null);
  };

  const setDefault = (model: ModelEntry) =>
    guard(async () => {
      await api.updateSettings({ defaults: { ...(settings.defaults ?? {}), [model.category]: model.key } });
      await refreshCatalog();
    }, `${model.name} menjadi default ${CATEGORY_LABELS[model.category] ?? model.category}`);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-100">Model Library</h1>
          <p className="text-xs text-slate-400">
            Katalog adapter per kategori. Status dihitung dari availability, kunci API, dan GPU.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          loading={checking}
          icon={<RefreshCw className="h-3.5 w-3.5" />}
          onClick={() => void refreshModelsHealth()}
        >
          Periksa semua
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <div className="relative w-64">
          <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-500" />
          <Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Cari model…" className="pl-9" />
        </div>
        <div className="flex flex-wrap gap-1">
          {['all', ...CATEGORIES].map((key) => (
            <button
              key={key}
              onClick={() => setCategory(key)}
              className={`rounded-lg px-2.5 py-1.5 text-xs transition ${
                category === key ? 'bg-indigo-600 text-white' : 'bg-slate-900 text-slate-400 hover:text-slate-200'
              }`}
            >
              {key === 'all' ? 'Semua' : (CATEGORY_LABELS[key] ?? key)}
            </button>
          ))}
        </div>
      </div>

      {groups.length === 0 ? (
        <Empty title="Tidak ada model" description="Ubah kata kunci atau kategori." />
      ) : (
        groups.map((group) => (
          <Card key={group.key} title={CATEGORY_LABELS[group.key] ?? group.key} subtitle={`${group.items.length} model`}>
            <div className="grid gap-3 lg:grid-cols-2">
              {group.items.map((model) => {
                const health = modelHealth[model.key];
                return (
                  <div key={model.key} className="rounded-lg border border-slate-800 bg-slate-950 p-3">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold text-slate-100">{model.name}</span>
                          {model.is_default && <Badge tone="indigo">Default</Badge>}
                        </div>
                        <p className="text-[11px] text-slate-500">
                          {model.key} · {model.provider || 'lokal'} · {model.mode}
                        </p>
                      </div>
                      <Badge tone={modelStatusTone(model.status)}>{model.status}</Badge>
                    </div>

                    <div className="mt-2 flex flex-wrap gap-1.5">
                      <Badge tone={model.tested ? 'emerald' : 'slate'}>{model.tested ? 'Teruji' : 'Belum teruji'}</Badge>
                      {!model.ai && <Badge tone="amber">Bukan AI</Badge>}
                      {model.license && <Badge tone="slate">{model.license}</Badge>}
                      {model.hardware && <Badge tone="slate">{model.hardware}</Badge>}
                      {model.cost && <Badge tone="slate">{model.cost}</Badge>}
                    </div>

                    {model.notes && <p className="mt-2 text-xs text-slate-400">{model.notes}</p>}

                    {health && (
                      <p className="mt-2 flex items-center gap-2 text-xs">
                        <Dot tone={health.ok ? 'emerald' : 'red'} />
                        <span className={health.ok ? 'text-emerald-300' : 'text-red-300'}>{health.detail}</span>
                      </p>
                    )}

                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <Button
                        size="sm"
                        variant="secondary"
                        loading={testing === model.key}
                        disabled={!model.implemented}
                        onClick={() => void test(model.key)}
                      >
                        Uji
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        icon={<Star className="h-3.5 w-3.5" />}
                        disabled={model.is_default || !model.implemented}
                        onClick={() => setDefault(model)}
                      >
                        Jadikan default
                      </Button>
                      {model.docs_url && (
                        <a
                          href={model.docs_url}
                          target="_blank"
                          rel="noreferrer"
                          className="ml-auto inline-flex items-center gap-1 text-xs text-indigo-400 hover:underline"
                        >
                          Dokumentasi
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>
        ))
      )}
    </div>
  );
}
