/**
 * Uji kontrak: memanggil setiap fungsi `api` terhadap backend sungguhan.
 *
 * Dilewati kecuali D4AI_CONTRACT_URL diisi:
 *   D4AI_CONTRACT_URL=http://127.0.0.1:8010 npx vitest run src/test/contract.test.ts
 *
 * Tambahkan D4AI_CONTRACT_WORKFLOW=1 untuk menjalankan workflow penuh (butuh model lokal,
 * beberapa menit).
 */

import { afterAll, beforeAll, describe, expect, it } from 'vitest';

import { api } from '../api';
import { EMPTY_SPEC, STAGE_KEYS, type Project } from '../types';

const env: Record<string, string | undefined> = (globalThis as any).process?.env ?? {};
const base = env.D4AI_CONTRACT_URL;
const fullWorkflow = env.D4AI_CONTRACT_WORKFLOW === '1';

const suite = base ? describe : describe.skip;
const originalFetch = globalThis.fetch;

async function waitForJob(jobId: string, timeoutMs: number) {
  const deadline = Date.now() + timeoutMs;
  for (;;) {
    const job = await api.job(jobId);
    if (['Completed', 'Failed', 'Cancelled'].includes(job.status)) return job;
    if (Date.now() > deadline) throw new Error(`Job ${jobId} tidak selesai dalam ${timeoutMs} ms (${job.status})`);
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
}

suite('kontrak API dengan backend sungguhan', () => {
  let project: Project;

  beforeAll(() => {
    globalThis.fetch = (input: any, init?: any) => originalFetch(new URL(String(input), base), init);
  });

  afterAll(async () => {
    try {
      // Pembersihan harus memakai fetch yang sudah diberi base URL.
      if (project) await api.deleteProject(project.id);
      await api.resetSettings();
    } catch {
      /* backend mungkin sudah berhenti */
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it('kesehatan, autentikasi, katalog', async () => {
    const health = await api.health();
    expect(health.status).toBe('ok');
    expect(health.database.ok).toBe(true);
    expect(health.worker.running).toBe(true);
    expect(typeof health.ffmpeg.version).toBe('string');
    expect(health.resources).toBeTypeOf('object');

    const auth = await api.authStatus();
    expect(auth.enabled).toBe(false);
    expect(auth.authenticated).toBe(true);

    const catalog = await api.models();
    expect(catalog.models.length).toBeGreaterThan(20);
    expect(catalog.categories).toContain('llm');
    for (const model of catalog.models) {
      expect(model).toMatchObject({
        key: expect.any(String),
        name: expect.any(String),
        category: expect.any(String),
        adapter: expect.any(String),
        mode: expect.stringMatching(/^(local|cloud)$/),
        ai: expect.any(Boolean),
        tested: expect.any(Boolean),
        implemented: expect.any(Boolean),
        configured: expect.any(Boolean),
        is_default: expect.any(Boolean),
      });
      expect(typeof model.status).toBe('string');
    }
    expect(catalog.models.filter((model) => model.is_default).length).toBeGreaterThanOrEqual(7);

    const providers = await api.providers();
    expect(providers.length).toBeGreaterThan(5);
    expect(providers[0]).toMatchObject({ key: expect.any(String), categories: expect.any(Array), configured: expect.any(Boolean) });

    const settings = await api.settings();
    expect(settings.values.mode).toBe('local');
    expect(settings.values.defaults.llm).toBe('llama_cpp');
    expect(settings.categories).toContain('image');
  });

  it('kesehatan model dan uji koneksi', async () => {
    const all = await api.modelsHealth();
    expect(all.models.length).toBeGreaterThan(20);
    for (const item of all.models) {
      expect(item).toMatchObject({ key: expect.any(String), ok: expect.any(Boolean), detail: expect.any(String) });
    }
    const one = await api.modelHealth('llama_cpp');
    expect(one.key).toBe('llama_cpp');
    const tested = await api.testModel('llama_cpp');
    expect(tested.ok).toBe(true);
    const provider = await api.testProvider('gemini');
    expect(provider.provider).toBe('gemini');
    expect(Array.isArray(provider.results)).toBe(true);
  }, 120_000);

  it('proyek: buat, baca, ubah, daftar', async () => {
    project = await api.createProject({
      name: 'Kontrak Uji',
      idea: 'Kucing kecil mencari jalan pulang di tengah hujan.',
      description: 'uji kontrak',
      language: 'id',
      mode: 'local',
      settings: { scene_count: 2 },
    });
    expect(project.id).toMatch(/^prj_/);
    expect(project.stage_summary.create_project).toBe('completed');
    expect(project.stage_summary.idea).toBe('completed');
    expect(project.scene_count).toBe(0);

    const detail = await api.project(project.id);
    expect(detail.stages.map((stage) => stage.key)).toEqual(STAGE_KEYS);
    expect(detail.stages.find((stage) => stage.key === 'idea')?.data.idea).toContain('Kucing');
    expect(detail.scenes).toEqual([]);
    expect(detail.characters).toEqual([]);
    expect(detail.assets).toEqual([]);

    const updated = await api.updateProject(project.id, { name: 'Kontrak Uji 2', idea: 'Kucing pulang.' });
    expect(updated.name).toBe('Kontrak Uji 2');
    expect(updated.idea).toBe('Kucing pulang.');

    const list = await api.projects();
    expect(list.some((item) => item.id === project.id)).toBe(true);
  });

  it('tahap: data manual, versi, pulihkan', async () => {
    const stages = await api.stages(project.id);
    expect(stages).toHaveLength(13);
    expect(stages[0]).toMatchObject({ key: 'create_project', order_index: 1, agent: null });

    const saved = await api.updateStageData(project.id, 'idea', { idea: 'Kucing pulang.', genre: 'drama' }, 'Uji');
    expect(saved.data.genre).toBe('drama');
    expect(saved.version_no).toBeGreaterThanOrEqual(2);

    const versions = await api.stageVersions(project.id, 'idea');
    expect(versions.length).toBeGreaterThanOrEqual(2);
    expect(versions[0].version_no).toBeGreaterThan(versions[1].version_no);

    const restored = await api.restoreStage(project.id, 'idea', versions[versions.length - 1].version_no);
    expect(restored.data.idea).toContain('Kucing');
  });

  it('scene: tambah, ubah, urutkan, hapus', async () => {
    const first = await api.createScene(project.id, { ...EMPTY_SPEC, title: 'Hujan', narration: 'Hujan turun.' });
    expect(first.order_index).toBe(0);
    expect(first.spec.title).toBe('Hujan');
    expect(first.spec.duration_sec).toBe(5);

    const second = await api.createScene(project.id, { title: 'Pulang' }, first.id);
    expect(second.order_index).toBe(1);
    expect(second.spec.shot.composition).toBe('');

    const patched = await api.updateScene(project.id, second.id, {
      ...second.spec,
      visual: 'Kucing melangkah',
      camera: { direction: 'left', strength: 0.2, rotation: 0 },
    });
    expect(patched.spec.visual).toBe('Kucing melangkah');
    expect(patched.spec.camera.direction).toBe('left');
    expect(patched.revision).toBe(2);

    const reordered = await api.reorderScenes(project.id, [second.id, first.id]);
    expect(reordered.map((scene) => scene.id)).toEqual([second.id, first.id]);

    const scenes = await api.scenes(project.id);
    expect(scenes.map((scene) => scene.order_index)).toEqual([0, 1]);

    const removed = await api.deleteScene(project.id, second.id);
    expect(removed.deleted).toBe(second.id);
    expect((await api.scenes(project.id)).map((scene) => scene.id)).toEqual([first.id]);
    await api.deleteScene(project.id, first.id);
  });

  it('karakter, aset, agent, job', async () => {
    expect(await api.characters(project.id)).toEqual([]);
    expect(await api.assets(project.id)).toEqual([]);
    expect(await api.assets(project.id, 'image')).toEqual([]);

    const catalog = await api.agents();
    expect(catalog.agents).toHaveLength(13);
    expect(catalog.agents.filter((agent) => agent.agent).length).toBe(10);

    expect(await api.agentRuns(project.id)).toEqual([]);
    expect(await api.jobs(project.id)).toEqual([]);
    expect(await api.workflow(project.id)).toMatchObject({ workflow: null, history: [], jobs: [] });
  });

  it('workflow: mulai, tunggu review, batalkan', async () => {
    const started = await api.startWorkflow(project.id, { from_stage: 'research', to_stage: 'script', review: true, auto_fix: false });
    expect(started.workflow.status).toBe('active');
    expect(started.job.kind).toBe('workflow');

    const current = await api.workflow(project.id);
    expect(current.workflow?.id).toBe(started.workflow.id);
    expect(current.jobs.some((job) => job.id === started.job.id)).toBe(true);

    // Menunggu sampai jeda review, lalu batalkan: job tidak boleh menggantung di "Waiting for User".
    const deadline = Date.now() + 180_000;
    for (;;) {
      const job = await api.job(started.job.id);
      if (job.status !== 'Pending' && job.status !== 'Running') break;
      if (Date.now() > deadline) throw new Error('Job tidak mencapai jeda review');
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
    const cancelled = await api.cancelWorkflow(project.id);
    expect(cancelled).toMatchObject({ jobs: 1, workflows: 1 });

    const job = await waitForJob(started.job.id, 30_000);
    expect(job.status).toBe('Cancelled');
    const after = await api.workflow(project.id);
    expect(after.workflow?.status).toBe('cancelled');
  }, 240_000);

  it('pengaturan dan kunci provider', async () => {
    const updated = await api.updateSettings({ fps: 30, transition: 'dissolve', defaults: { ...(await api.settings()).values.defaults, image: 'procedural' } });
    expect(updated.values.fps).toBe(30);
    expect(updated.values.transition).toBe('dissolve');

    const reset = await api.resetSettings();
    expect(reset.values.fps).toBe(24);
    expect(reset.values.transition).toBe('fade');

    const saved = await api.setProviderKey('gemini', 'dummy-key-1234', 'https://example.invalid/v1');
    expect(saved).toMatchObject({ key: 'gemini', configured: true });
    expect(saved.hint).not.toContain('dummy-key-1234');
    const providers = await api.providers();
    expect(providers.find((provider) => provider.key === 'gemini')?.configured).toBe(true);
    const removed = await api.deleteProviderKey('gemini');
    expect(removed.configured).toBe(false);
  });

  it('pratinjau TTS', async () => {
    const voices = await api.ttsVoices();
    expect(voices.adapter).toBe('supertonic');
    expect(voices.voices.length).toBeGreaterThan(0);
    expect(voices.voices[0]).toMatchObject({ id: expect.any(String), name: expect.any(String) });

    const preview = await api.ttsPreview({ text: 'Hujan turun di kota.', speaker: 0, speed: 1, lang: 'id' });
    expect(preview.url).toMatch(/^\/api\/previews\/tts_/);
    expect(preview.duration).toBeGreaterThan(0.3);
    const response = await fetch(new URL(preview.url, base));
    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toContain('audio');
  }, 120_000);

  (fullWorkflow ? it : it.skip)(
    'workflow penuh sampai video final',
    async () => {
      await api.updateSettings({ resolution: '640x360', fps: 24 });
      const full = await api.createProject({
        name: 'Kontrak E2E',
        idea: 'Seekor kucing kecil mencari jalan pulang di tengah hujan.',
        settings: { scene_count: 2 },
      });
      try {
        const started = await api.startWorkflow(full.id, { to_stage: 'final', review: false, auto_fix: false });
        const job = await waitForJob(started.job.id, 900_000);
        expect(job.status).toBe('Completed');

        const detail = await api.project(full.id);
        expect(detail.stages.every((stage) => stage.status === 'completed')).toBe(true);
        expect(detail.scenes.length).toBeGreaterThanOrEqual(1);
        const final = detail.assets.find((asset) => asset.kind === 'final');
        expect(final).toBeDefined();
        const response = await fetch(new URL(final!.url, base));
        expect(response.status).toBe(200);
        expect(response.headers.get('content-type')).toContain('video/mp4');

        const runs = await api.agentRuns(full.id);
        expect(runs).toHaveLength(11);
        expect(runs.every((run) => run.status === 'Completed')).toBe(true);
        const logs = await api.agentLogs(runs[0].id);
        expect(Array.isArray(logs)).toBe(true);
      } finally {
        await api.deleteProject(full.id);
        await api.resetSettings();
      }
    },
    960_000,
  );
});
