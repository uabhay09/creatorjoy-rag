'use client';

import { useState, type FormEvent } from 'react';
import { startIngest, waitForJob, type IngestResult } from '@/lib/api';

type Props = { onIngested: (result: IngestResult) => void };

export default function IngestForm({ onIngested }: Props) {
  const [url, setUrl] = useState('');
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState('');
  const [error, setError] = useState('');
  const [warnings, setWarnings] = useState<string[]>([]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!url.trim() || busy) return;

    setBusy(true);
    setError('');
    setWarnings([]);
    setProgress('Starting...');
    try {
      const jobId = await startIngest(url.trim());
      const result = await waitForJob(jobId, setProgress);
      setWarnings(result.warnings);
      setUrl('');
      onIngested(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong');
    } finally {
      setBusy(false);
      setProgress('');
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <label className="block text-sm font-medium text-slate-700" htmlFor="video-url">
        Add a YouTube or Instagram video
      </label>
      <input
        id="video-url"
        type="url"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        placeholder="https://www.youtube.com/watch?v=..."
        disabled={busy}
        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-indigo-500 disabled:opacity-60"
      />
      <button
        type="submit"
        disabled={busy || !url.trim()}
        className="w-full rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {busy ? 'Processing...' : 'Ingest video'}
      </button>

      {busy && <p className="text-sm text-indigo-700">{progress}</p>}
      {error && <p className="text-sm text-red-600">{error}</p>}
      {warnings.length > 0 && (
        <ul className="list-disc space-y-1 pl-5 text-sm text-amber-700">
          {warnings.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      )}
    </form>
  );
}