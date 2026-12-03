/** Pratinjau aset: gambar, video, atau audio. */

import { FileText } from 'lucide-react';

import { cn } from '../lib/format';
import type { Asset } from '../types';

export function AssetPreview({
  asset,
  className,
  controls = true,
}: {
  asset: Asset;
  className?: string;
  controls?: boolean;
}) {
  const { url, mime, name } = asset;
  if (mime.startsWith('image/')) {
    return <img src={url} alt={name} loading="lazy" className={cn('rounded-lg object-cover', className)} />;
  }
  if (mime.startsWith('video/')) {
    return (
      <video
        src={url}
        controls={controls}
        preload="metadata"
        className={cn('rounded-lg bg-black', className)}
      />
    );
  }
  if (mime.startsWith('audio/')) {
    return <audio src={url} controls preload="metadata" className={cn('w-full', className)} />;
  }
  return (
    <a
      href={url}
      target="_blank"
      rel="noreferrer"
      className="inline-flex items-center gap-2 text-xs text-indigo-400 underline"
    >
      <FileText className="h-4 w-4" />
      {name}
    </a>
  );
}

export function AssetMeta({ asset }: { asset: Asset }) {
  const meta = asset.meta ?? {};
  return (
    <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
      <span>v{asset.version_no}</span>
      {asset.provider && <span>· {asset.provider}</span>}
      {asset.model && <span>· {asset.model}</span>}
      {meta.ai === false && <span className="text-amber-400">· bukan AI</span>}
      {typeof meta.duration === 'number' && <span>· {meta.duration.toFixed(1)} dtk</span>}
    </div>
  );
}
