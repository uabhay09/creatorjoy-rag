'use client';

import { useCallback, useEffect, useState } from 'react';
import IngestForm from '@/components/IngestForm';
import VideoList from '@/components/VideoList';
import ChatWindow from '@/components/ChatWindow';
import { deleteVideo, listVideos, type Video } from '@/lib/api';

export default function Home() {
  const [videos, setVideos] = useState<Video[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const refresh = useCallback(async () => {
    try {
      setVideos(await listVideos());
      setLoadError('');
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Could not load videos');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  function toggle(videoId: string) {
    setSelected((prev) =>
      prev.includes(videoId) ? prev.filter((id) => id !== videoId) : [...prev, videoId],
    );
  }

  async function remove(videoId: string) {
    try {
      await deleteVideo(videoId);
      setSelected((prev) => prev.filter((id) => id !== videoId));
      await refresh();
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Could not delete the video');
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <main className="mx-auto flex max-w-6xl flex-col gap-6 p-6 md:flex-row">
        <aside className="w-full space-y-6 md:w-96 md:shrink-0">
          <header>
            <h1 className="text-xl font-semibold"> Video Intelligence</h1>
            <p className="text-sm text-slate-600">
              Turn YouTube and Instagram videos into a knowledge base you can chat with.
            </p>
          </header>

          <section className="rounded-xl border border-slate-200 bg-white p-4">
            <IngestForm onIngested={() => refresh()} />
          </section>

          <section>
            <h2 className="mb-2 text-sm font-semibold text-slate-700">
              Your videos {selected.length > 0 && `(${selected.length} selected)`}
            </h2>
            {loadError && <p className="mb-2 text-sm text-red-600">{loadError}</p>}
            <VideoList
              videos={videos}
              selected={selected}
              loading={loading}
              onToggle={toggle}
              onDelete={remove}
            />
          </section>
        </aside>

               <section className="flex-1 rounded-xl border border-slate-200 bg-white">
          <ChatWindow selectedVideoIds={selected} hasVideos={videos.length > 0} />
        </section>
      </main>
    </div>
  );
}