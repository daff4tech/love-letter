/** Panel log agent secara real-time (dari event SSE). */

import { useEffect, useRef } from 'react';
import { Trash2 } from 'lucide-react';

import { cn, formatTime } from '../lib/format';
import type { LogEntry } from '../types';
import { Button } from './ui';

const LEVEL_STYLE: Record<string, string> = {
  info: 'text-slate-300',
  warning: 'text-amber-300',
  error: 'text-red-300',
};

export function LogPanel({
  logs,
  onClear,
  className,
  emptyText = 'Belum ada log. Jalankan workflow untuk melihat aktivitas agent.',
}: {
  logs: LogEntry[];
  onClear?: () => void;
  className?: string;
  emptyText?: string;
}) {
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: 'end' });
  }, [logs.length]);

  return (
    <div className={cn('flex flex-col', className)}>
      {onClear && (
        <div className="mb-2 flex justify-end">
          <Button variant="ghost" size="sm" icon={<Trash2 className="h-3.5 w-3.5" />} onClick={onClear}>
            Bersihkan
          </Button>
        </div>
      )}
      <div className="max-h-80 min-h-40 flex-1 overflow-y-auto rounded-lg border border-slate-800 bg-slate-950 p-3 font-mono text-xs">
        {logs.length === 0 ? (
          <p className="text-slate-500">{emptyText}</p>
        ) : (
          logs.map((log) => (
            <div key={log.id} className="flex gap-2 py-0.5">
              <span className="shrink-0 text-slate-600">{formatTime(log.ts)}</span>
              {log.agent_name && <span className="shrink-0 text-indigo-400">[{log.agent_name}]</span>}
              <span className={cn('whitespace-pre-wrap break-words', LEVEL_STYLE[log.level] ?? 'text-slate-300')}>
                {log.message}
              </span>
            </div>
          ))
        )}
        <div ref={bottom} />
      </div>
    </div>
  );
}
