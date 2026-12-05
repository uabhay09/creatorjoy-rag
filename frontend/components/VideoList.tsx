'use client';

import type { Video } from '@/lib/api';

type Props = {
  videos: Video[];
  selected: string[];
  loading: boolean;
  onToggle: (videoId: string) => void;
  onDelete: (videoId: string) => void;
};

const compact = new Intl.NumberFormat('en', { notation: 'compact' });

function sourceLabel(source?: string) {
  if (source === 'native') return 'Captions';
  if (source === 'whisper') return 'Transcribed audio';
  return 'Metadata only';
}

export default function VideoList({ videos, selected, loading, onToggle, onDelete }: Props) {
  if (loading) return <p className="text-sm text-slate-500">Loading videos...</p>;
  if (videos.length === 0) {
    return <p className="text-sm text-slate-500">No videos yet. Add one above to get started.</p>;
  }

  return (
    <ul className="space-y-2">
      {videos.map((v) => {
        const isSelected = selected.includes(v.video_id);
        return (
          <li
            key={v.video_id}
            className={`rounded-lg border p-3 text-sm ${
              isSelected ? 'border-indigo-500 bg-indigo-50' : 'border-slate-200 bg-white'
            }`}
          >
            <div className="flex items-start gap-2">
              <input
                type="checkbox"
                checked={isSelected}
                onChange={() => onToggle(v.video_id)}
                className="mt-1"
                aria-label={`Select ${v.title}`}
              />
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium text-slate-900" title={v.title}>
                  {v.title || v.video_id}
                </p>
                <p className="truncate text-slate-600">{v.creator || 'Unknown creator'}</p>
                <p className="mt-1 flex flex-wrap gap-x-2 text-xs text-slate-500">
                  <span className="capitalize">{v.platform}</span>
                  {v.views != null && <span>{compact.format(v.views)} views</span>}
                  <span>{sourceLabel(v.transcript_source)}</span>
                </p>
              </div>
              <button
                onClick={() => onDelete(v.video_id)}
                className="text-xs text-slate-400 hover:text-red-600"
                aria-label={`Delete ${v.title}`}
              >
                Delete
              </button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}