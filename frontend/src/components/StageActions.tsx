/** Tombol dan status untuk menjalankan sebuah tahap. */

import { Play } from 'lucide-react';

import { api } from '../api';
import { stageStatusLabel, stageStatusTone } from '../lib/format';
import { useApp } from '../store';
import type { StageKey } from '../types';
import { Badge, Button } from './ui';

export function StageActions({
  stageKey,
  label,
  onDone,
}: {
  stageKey: StageKey;
  label?: string;
  onDone?: () => void;
}) {
  const { project, guard, refreshCurrent } = useApp();
  const stage = project?.stages.find((item) => item.key === stageKey);
  const running = stage?.status === 'running';

  const run = () =>
    guard(async () => {
      if (!project) return undefined;
      const result = await api.runStage(project.project.id, stageKey);
      await refreshCurrent();
      onDone?.();
      return result;
    }, `Tahap ${stage?.name ?? stageKey} dijadwalkan`);

  return (
    <div className="flex flex-wrap items-center gap-2">
      {stage && <Badge tone={stageStatusTone(stage.status)}>{stageStatusLabel(stage.status)}</Badge>}
      <Button
        size="sm"
        icon={<Play className="h-3.5 w-3.5" />}
        loading={running}
        disabled={running}
        onClick={run}
      >
        {label ?? 'Jalankan'}
      </Button>
      {stage?.error && <span className="max-w-md truncate text-xs text-red-400">{stage.error}</span>}
    </div>
  );
}
