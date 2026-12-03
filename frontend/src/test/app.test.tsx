/** Uji render halaman utama dengan API tiruan. */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it } from 'vitest';

import App from '../App';
import { useApp } from '../store';
import { detail, mockFetch, models, project } from './fixtures';

function renderApp(path = '/') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  useApp.setState({ token: null, project: null, events: [], logs: [], error: null, toast: null });
  useApp.getState().disconnect();
});

describe('Dashboard', () => {
  it('menampilkan proyek dan ringkasan', async () => {
    mockFetch();
    renderApp('/');
    expect(await screen.findByText('Kucing Hujan')).toBeInTheDocument();
    expect(screen.getByText('Job aktif')).toBeInTheDocument();
    expect(screen.getByText('Model siap')).toBeInTheDocument();
  });
});

describe('My Projects', () => {
  it('membuka dialog buat proyek dan mengirim permintaan', async () => {
    const { calls } = mockFetch();
    const user = userEvent.setup();
    renderApp('/projects');
    await screen.findByText('Kucing Hujan');
    await user.click(screen.getByRole('button', { name: /Buat Proyek/i }));
    await user.type(screen.getByPlaceholderText(/Kucing di Kota Hujan/i), 'Proyek Uji');
    await user.click(screen.getByRole('button', { name: /^Buat$/i }));
    await waitFor(() =>
      expect(calls.some((call) => call.method === 'POST' && call.url === '/api/projects' && call.body.name === 'Proyek Uji')).toBe(true),
    );
  });
});

describe('Story Studio', () => {
  it('memuat proyek dan menyimpan ide', async () => {
    const { calls } = mockFetch();
    const user = userEvent.setup();
    renderApp(`/p/${project.id}/story`);
    const textarea = await screen.findByDisplayValue(project.idea);
    await user.clear(textarea);
    await user.type(textarea, 'Ide baru');
    await user.click(screen.getByRole('button', { name: /Simpan ide/i }));
    await waitFor(() =>
      expect(
        calls.some((call) => call.method === 'PATCH' && call.url === `/api/projects/${project.id}` && call.body.idea === 'Ide baru'),
      ).toBe(true),
    );
    expect(screen.getByText('13. Video Final')).toBeInTheDocument();
  });
});

describe('Studio media', () => {
  it('Image Studio menampilkan gambar dan prompt', async () => {
    mockFetch();
    renderApp(`/p/${project.id}/images`);
    expect(await screen.findByDisplayValue('kucing di jalan basah')).toBeInTheDocument();
    expect(document.querySelector('img')?.getAttribute('src')).toBe(detail.scenes[0].assets.image[0].url);
  });

  it('Animation Studio menampilkan klip video', async () => {
    mockFetch();
    renderApp(`/p/${project.id}/animation`);
    expect(await screen.findByDisplayValue('zoom in')).toBeInTheDocument();
    expect(document.querySelector('video')?.getAttribute('src')).toBe(detail.scenes[0].assets.clip[0].url);
  });

  it('Audio Studio menampilkan baris suara dan pemutar audio', async () => {
    mockFetch();
    renderApp(`/p/${project.id}/audio`);
    expect(await screen.findByText('Hujan turun di kota.')).toBeInTheDocument();
    expect(document.querySelectorAll('audio').length).toBeGreaterThanOrEqual(3);
  });
});

describe('Video Editor', () => {
  it('menampilkan video final, timeline, dan QC', async () => {
    mockFetch({
      [`/api/projects/${project.id}`]: {
        ...detail,
        stages: detail.stages.map((stage) =>
          stage.key === 'edit'
            ? { ...stage, data: { duration_sec: 8, starts: [0], scene_durations: [8], subtitle_lines: 1, transition: 'fade', resolution: '1280x720', fps: 24 } }
            : stage.key === 'qc'
              ? { ...stage, data: { passed: true, score: 100, issues: [], checks: [{ name: 'Level audio', ok: true, detail: 'ok' }] } }
              : stage,
        ),
      },
    });
    renderApp(`/p/${project.id}/editor`);
    expect(await screen.findByText('Timeline')).toBeInTheDocument();
    await waitFor(() => expect(document.querySelector('video')?.getAttribute('src')).toBe(detail.assets[0].url));
    expect(screen.getByText('Lolos · skor 100')).toBeInTheDocument();
  });
});

describe('AI Agents', () => {
  it('menampilkan kontrol workflow dan graf tahap', async () => {
    mockFetch();
    renderApp(`/p/${project.id}/agents`);
    expect(await screen.findByText('Kontrol Workflow')).toBeInTheDocument();
    expect(screen.getByText('Graf 13 tahap')).toBeInTheDocument();
    await waitFor(() => expect(screen.getAllByText('Riset').length).toBeGreaterThan(0));
  });
});

describe('Model Library', () => {
  it('menampilkan katalog dan menandai model non-AI', async () => {
    mockFetch();
    renderApp('/models');
    expect(await screen.findByText(models[0].name)).toBeInTheDocument();
    expect(screen.getByText('Kartu Prosedural')).toBeInTheDocument();
    expect(screen.getAllByText('Bukan AI').length).toBeGreaterThan(0);
    expect(screen.getByText('Butuh API key')).toBeInTheDocument();
  });
});

describe('Settings', () => {
  it('menampilkan form dan menyimpan perubahan', async () => {
    const { calls } = mockFetch();
    const user = userEvent.setup();
    renderApp('/settings');
    await screen.findByText('Mode operasi');
    const fps = screen.getByDisplayValue('24');
    await user.clear(fps);
    await user.type(fps, '30');
    await user.click(screen.getByRole('button', { name: /^Simpan$/i }));
    await waitFor(() =>
      expect(calls.some((call) => call.method === 'PUT' && call.url === '/api/settings' && call.body.values.fps === 30)).toBe(true),
    );
  });
});
