/** Hook untuk halaman yang selalu berada di dalam proyek yang sudah dimuat. */

import { useApp } from '../store';
import type { ProjectDetail, Stage, StageKey } from '../types';

export interface ProjectContext extends ProjectDetail {
  stage: (key: StageKey) => Stage | undefined;
  stageData: (key: StageKey) => Record<string, any>;
}

export function useProject(): ProjectContext {
  const project = useApp((state) => state.project);
  if (!project) {
    throw new Error('useProject hanya boleh dipakai di dalam ProjectLayout.');
  }
  const stage = (key: StageKey) => project.stages.find((item) => item.key === key);
  const stageData = (key: StageKey) => stage(key)?.data ?? {};
  return { ...project, stage, stageData };
}
