/** Editor JSON sederhana dengan validasi langsung. */

import { useEffect, useState } from 'react';

import { Textarea } from './ui';

export function JsonEditor({
  value,
  onChange,
  rows = 10,
  disabled = false,
}: {
  value: unknown;
  onChange: (value: any) => void;
  rows?: number;
  disabled?: boolean;
}) {
  const serialized = JSON.stringify(value ?? {}, null, 2);
  const [text, setText] = useState(serialized);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setText(serialized);
    setError(null);
  }, [serialized]);

  const handle = (next: string) => {
    setText(next);
    try {
      const parsed = JSON.parse(next);
      setError(null);
      onChange(parsed);
    } catch (parseError) {
      setError((parseError as Error).message);
    }
  };

  return (
    <div>
      <Textarea
        value={text}
        rows={rows}
        spellCheck={false}
        disabled={disabled}
        onChange={(event) => handle(event.target.value)}
        className="font-mono text-xs"
      />
      {error && <p className="mt-1 text-xs text-red-400">JSON tidak valid: {error}</p>}
    </div>
  );
}
