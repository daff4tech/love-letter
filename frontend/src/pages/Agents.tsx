/** AI Agents: graf workflow 13 tahap, kontrol jalankan, dan panel detail agent. */

import { useEffect, useMemo, useState } from 'react';
import { Background, Controls, Handle, Position, ReactFlow, type Edge, type Node, type NodeProps } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { Play, Square } from 'lucide-react';

import { api } from '../api';
import { LogPanel } from '../components/LogPanel';
import { Badge, Button, Card, Field, JsonBlock, Select, Toggle } from '../components/ui';
import {
  cn,
  formatDate,
  jobStatusLabel,
  jobStatusTone,
  stageStatusLabel,
  stageStatusTone,
  workflowStatusLabel,
} from '../lib/format';
import { useProject } from '../lib/useProject';
import { useApp } from '../store';
import {
  STAGE_DEPENDENCIES,
  STAGE_KEYS,
  STAGE_NAMES,
  type AgentLog,
  type StageKey,
} from '../types';

interface StageNodeData extends Record<string, unknown> {
  key: StageKey;
  order: number;
  name: string;
  status: string;
  agentName: string;
  selected: boolean;
}

type StageNode = Node<StageNodeData, 'stage'>;

const STATUS_BORDER: Record<string, string> = {
  completed: 'border-emerald-500/50',
  running: 'border-blue-500',
  failed: 'border-red-500',
  waiting_user: 'border-amber-500',
  pending: 'border-slate-700',
  cancelled: 'border-slate-700',
};

function StageNodeView({ data }: NodeProps<StageNode>) {
  const tone = stageStatusTone(data.status);
  return (
    <div
      className={cn(
        'w-44 rounded-xl border-2 bg-slate-900 px-3 py-2 shadow-lg transition',
        STATUS_BORDER[data.status] ?? 'border-slate-700',
        data.selected && 'ring-2 ring-indigo-500',
      )}
    >
      <Handle type="target" position={Position.Left} className="!bg-slate-600" />
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] text-slate-500">{data.order}</span>
        <Badge tone={tone}>{stageStatusLabel(data.status)}</Badge>
      </div>
      <p className="mt-1 text-sm font-semibold text-slate-100">{data.name}</p>
      <p className="truncate text-[11px] text-slate-400">{data.agentName || 'Input pengguna'}</p>
      <Handle type="source" position={Position.Right} className="!bg-slate-600" />
    </div>
  );
}

const nodeTypes = { stage: StageNodeView };

export default function Agents() {
  const { project, stages } = useProject();
  const { agents, runs, jobs, logs, workflow, guard, refreshCurrent } = useApp();
  const [selected, setSelected] = useState<StageKey>('research');
  const [fromStage, setFromStage] = useState('');
  const [toStage, setToStage] = useState('final');
  const [review, setReview] = useState(false);
  const [autoFix, setAutoFix] = useState(false);
  const [runLogs, setRunLogs] = useState<AgentLog[]>([]);

  const agentByStage = useMemo(() => {
    const map = new Map<string, (typeof agents)[number]>();
    for (const agent of agents) map.set(agent.stage, agent);
    return map;
  }, [agents]);

  const nodes: StageNode[] = useMemo(
    () =>
      stages.map((stage) => {
        const row = stage.order_index <= 7 ? 0 : 1;
        const column = stage.order_index <= 7 ? stage.order_index - 1 : stage.order_index - 8;
        const agent = agentByStage.get(stage.key);
        return {
          id: stage.key,
          type: 'stage',
          position: { x: column * 210, y: row * 150 },
          data: {
            key: stage.key,
            order: stage.order_index,
            name: stage.name,
            status: stage.status,
            agentName: agent?.agent_name ?? '',
            selected: stage.key === selected,
          },
        };
      }),
    [stages, agentByStage, selected],
  );

  const edges: Edge[] = useMemo(() => {
    const byKey = new Map(stages.map((stage) => [stage.key, stage]));
    const list: Edge[] = [];
    for (const [key, deps] of Object.entries(STAGE_DEPENDENCIES) as Array<[StageKey, StageKey[]]>) {
      for (const dep of deps) {
        const target = byKey.get(key);
        list.push({
          id: `${dep}->${key}`,
          source: dep,
          target: key,
          type: 'smoothstep',
          animated: target?.status === 'running',
          style: { stroke: target?.status === 'completed' ? '#34d399' : '#475569', strokeWidth: 1.5 },
        });
      }
    }
    return list;
  }, [stages]);

  const stage = stages.find((item) => item.key === selected);
  const agent = agentByStage.get(selected);
  const stageRuns = runs.filter((run) => run.stage_key === selected);
  const latest = stageRuns[0];
  const liveLogs = logs.filter((log) => log.stage === selected);

  useEffect(() => {
    if (!latest) {
      setRunLogs([]);
      return;
    }
    let active = true;
    void api
      .agentLogs(latest.id)
      .then((result) => {
        if (active) setRunLogs(result);
      })
      .catch(() => {
        if (active) setRunLogs([]);
      });
    return () => {
      active = false;
    };
  }, [latest?.id, latest?.status, runs.length]);

  const start = () =>
    guard(async () => {
      const result = await api.startWorkflow(project.id, {
        from_stage: fromStage || null,
        to_stage: toStage || null,
        review,
        auto_fix: autoFix,
      });
      await refreshCurrent();
      return result;
    }, 'Workflow dimulai');

  const resume = () =>
    guard(async () => {
      const result = await api.continueWorkflow(project.id);
      await refreshCurrent();
      return result;
    }, 'Workflow dilanjutkan');

  const cancel = () =>
    guard(async () => {
      const result = await api.cancelWorkflow(project.id);
      await refreshCurrent();
      return result;
    }, 'Workflow dibatalkan');

  const runStage = () =>
    guard(async () => {
      const result = await api.runStage(project.id, selected);
      await refreshCurrent();
      return result;
    }, `Tahap ${STAGE_NAMES[selected]} dijadwalkan`);

  const waiting = workflow?.status === 'waiting_user';

  return (
    <div className="space-y-5">
      <Card
        title="Kontrol Workflow"
        subtitle="Jalankan seluruh alur atau sebagian tahap."
        actions={
          workflow && (
            <Badge tone={workflow.status === 'done' ? 'emerald' : workflow.status === 'failed' ? 'red' : workflow.status === 'waiting_user' ? 'amber' : 'blue'}>
              {workflowStatusLabel(workflow.status)}
            </Badge>
          )
        }
      >
        <div className="grid gap-3 lg:grid-cols-[1fr_1fr_auto]">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Dari tahap">
              <Select value={fromStage} onChange={(event) => setFromStage(event.target.value)}>
                <option value="">Otomatis (tahap yang belum selesai)</option>
                {STAGE_KEYS.map((key) => (
                  <option key={key} value={key}>
                    {STAGE_NAMES[key]}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Sampai tahap">
              <Select value={toStage} onChange={(event) => setToStage(event.target.value)}>
                {STAGE_KEYS.map((key) => (
                  <option key={key} value={key}>
                    {STAGE_NAMES[key]}
                  </option>
                ))}
              </Select>
            </Field>
          </div>
          <div className="space-y-2">
            <Toggle checked={review} onChange={setReview} label="Review tiap tahap" description="Berhenti setelah tiap tahap untuk persetujuan." />
            <Toggle checked={autoFix} onChange={setAutoFix} label="Perbaikan otomatis" description="Regenerasi aset yang bermasalah lalu ulangi QC." />
          </div>
          <div className="flex flex-col justify-end gap-2">
            {waiting ? (
              <Button icon={<Play className="h-4 w-4" />} onClick={resume}>
                Lanjutkan
              </Button>
            ) : (
              <Button icon={<Play className="h-4 w-4" />} onClick={start}>
                Jalankan
              </Button>
            )}
            <Button variant="secondary" icon={<Square className="h-4 w-4" />} onClick={cancel}>
              Batalkan
            </Button>
          </div>
        </div>
        {workflow?.message && <p className="mt-3 text-xs text-amber-300">{workflow.message}</p>}
      </Card>

      <div className="grid gap-5 xl:grid-cols-[1.6fr_1fr]">
        <Card title="Graf 13 tahap" subtitle="Klik tahap untuk melihat detail agent." bodyClassName="p-0">
          <div className="h-[420px] w-full">
            <ReactFlow
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              fitView
              fitViewOptions={{ padding: 0.15 }}
              nodesDraggable={false}
              nodesConnectable={false}
              onNodeClick={(_, node) => setSelected(node.id as StageKey)}
              proOptions={{ hideAttribution: true }}
            >
              <Background color="#1e293b" gap={20} />
              <Controls showInteractive={false} />
            </ReactFlow>
          </div>
        </Card>

        <Card
          title={stage ? `${stage.order_index}. ${stage.name}` : 'Detail'}
          subtitle={agent?.agent_name ? `${agent.agent_name} — ${agent.role}` : 'Tahap diisi pengguna'}
          actions={
            stage && (
              <Badge tone={stageStatusTone(stage.status)}>{stageStatusLabel(stage.status)}</Badge>
            )
          }
        >
          <div className="space-y-3">
            <p className="text-xs text-slate-400">{agent?.description ?? '—'}</p>
            {stage?.error && <p className="rounded-lg border border-red-500/30 bg-red-500/10 p-2 text-xs text-red-300">{stage.error}</p>}
            {agent?.agent && (
              <Button size="sm" icon={<Play className="h-3.5 w-3.5" />} onClick={runStage} disabled={stage?.status === 'running'}>
                Jalankan tahap ini
              </Button>
            )}

            {latest && (
              <div className="space-y-1 text-xs">
                <div className="flex items-center gap-2">
                  <span className="text-slate-500">Run terakhir:</span>
                  <Badge tone={jobStatusTone(latest.status)}>{jobStatusLabel(latest.status)}</Badge>
                  <span className="text-slate-500">percobaan {latest.attempt}</span>
                </div>
                <p className="text-slate-500">{formatDate(latest.started_at)}</p>
                {latest.error && <p className="text-red-400">{latest.error}</p>}
              </div>
            )}

            <div>
              <p className="mb-1 text-xs font-medium text-slate-400">Log</p>
              <LogPanel
                logs={
                  liveLogs.length > 0
                    ? liveLogs
                    : runLogs.map((log) => ({
                        id: String(log.id),
                        ts: new Date(log.created_at).getTime() / 1000,
                        project_id: project.id,
                        agent: '',
                        agent_name: '',
                        stage: selected,
                        level: log.level,
                        message: log.message,
                      }))
                }
                emptyText="Belum ada log untuk tahap ini."
              />
            </div>

            {stage && Object.keys(stage.data).length > 0 && (
              <div>
                <p className="mb-1 text-xs font-medium text-slate-400">Keluaran tahap (v{stage.version_no})</p>
                <JsonBlock value={stage.data} />
              </div>
            )}
          </div>
        </Card>
      </div>

      <Card title="Job proyek ini">
        {jobs.length === 0 ? (
          <p className="text-xs text-slate-500">Belum ada job.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-slate-500">
                <tr>
                  <th className="pb-2">Waktu</th>
                  <th className="pb-2">Jenis</th>
                  <th className="pb-2">Tahap</th>
                  <th className="pb-2">Status</th>
                  <th className="pb-2">Progres</th>
                  <th className="pb-2">Pesan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {jobs.slice(0, 12).map((job) => (
                  <tr key={job.id}>
                    <td className="py-2 pr-2 whitespace-nowrap text-slate-500">{formatDate(job.created_at)}</td>
                    <td className="py-2 pr-2 text-slate-300">{job.kind}</td>
                    <td className="py-2 pr-2 text-slate-300">{job.stage_key ?? '—'}</td>
                    <td className="py-2 pr-2">
                      <Badge tone={jobStatusTone(job.status)}>{jobStatusLabel(job.status)}</Badge>
                    </td>
                    <td className="py-2 pr-2 text-slate-400">{Math.round((job.progress ?? 0) * 100)}%</td>
                    <td className="max-w-72 truncate py-2 text-slate-400">{job.error ?? job.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
