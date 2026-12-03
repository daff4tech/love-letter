/** Helper untuk scene: penggabungan spec dan pemformatan. */

import { api } from '../api';
import type { Scene, SceneSpec } from '../types';

export async function patchScene(
  projectId: string,
  scene: Scene,
  patch: Partial<SceneSpec>,
): Promise<Scene> {
  // Backend memvalidasi spec penuh, jadi field yang tidak diubah harus ikut dikirim.
  return api.updateScene(projectId, scene.id, { ...scene.spec, ...patch });
}

export function splitList(value: string): string[] {
  return value
    .split(/[,\n]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

export function joinList(values: string[] | undefined): string {
  return (values ?? []).join(', ');
}

export function currentAsset(scene: Scene, kind: string): Scene['assets'][string][number] | undefined {
  return scene.assets?.[kind]?.[0];
}
