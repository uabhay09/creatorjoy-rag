export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';

export type Video = {
  video_id: string;
  platform: 'youtube' | 'instagram';
  url: string;
  title: string;
  creator: string;
  views?: number | null;
  likes?: number | null;
  comments?: number | null;
  published?: string;
  duration?: number | null;
  transcript_source?: 'native' | 'whisper' | 'none';
};

export type IngestResult = {
  video_id: string;
  title: string;
  creator: string;
  transcript_source: string;
  chunks: number;
  warnings: string[];
};

type Job = {
  job_id: string;
  status: 'queued' | 'running' | 'done' | 'error';
  message: string;
  result?: IngestResult;
  error?: string;
};

async function errorMessage(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body.detail === 'string') return body.detail;
  } catch {
    // the body was not JSON
  }
  return `Request failed (${res.status})`;
}

export async function startIngest(url: string): Promise<string> {
  const res = await fetch(`${API_URL}/api/ingest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) throw new Error(await errorMessage(res));
  const data = await res.json();
  return data.job_id as string;
}

export async function getJob(jobId: string): Promise<Job> {
  const res = await fetch(`${API_URL}/api/ingest/${jobId}`);
  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function waitForJob(
  jobId: string,
  onProgress: (message: string) => void,
): Promise<IngestResult> {
  const deadline = Date.now() + 15 * 60 * 1000; // give up after 15 minutes
  while (Date.now() < deadline) {
    const job = await getJob(jobId);
    onProgress(job.message);
    if (job.status === 'done' && job.result) return job.result;
    if (job.status === 'error') throw new Error(job.error || 'Ingestion failed');
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
  throw new Error('Ingestion is taking too long. Check the server logs.');
}

export async function listVideos(): Promise<Video[]> {
  const res = await fetch(`${API_URL}/api/videos`, { cache: 'no-store' });
  if (!res.ok) throw new Error(await errorMessage(res));
  const data = await res.json();
  return data.videos as Video[];
}

export async function deleteVideo(videoId: string): Promise<void> {
  const res = await fetch(`${API_URL}/api/videos/${videoId}`, { method: 'DELETE' });
  if (!res.ok) throw new Error(await errorMessage(res));
}
export type Source = {
  label: string;
  type: 'metadata' | 'transcript';
  video_id: string;
  title: string;
  platform: string;
  snippet: string;
  timestamp?: string;
  link: string;
};

export type ChatEvent =
  | { type: 'meta'; standalone_question: string }
  | { type: 'token'; text: string }
  | { type: 'sources'; sources: Source[]; grounded: boolean }
  | { type: 'done' }
  | { type: 'error'; message: string };

export async function* streamChat(params: {
  sessionId: string;
  question: string;
  videoIds: string[];
}): AsyncGenerator<ChatEvent> {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: params.sessionId,
      question: params.question,
      video_ids: params.videoIds.length > 0 ? params.videoIds : null,
    }),
  });
  if (!res.ok || !res.body) throw new Error(await errorMessage(res));

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let boundary = buffer.indexOf('\n\n');
    while (boundary !== -1) {
      const raw = buffer.slice(0, boundary).trim();
      buffer = buffer.slice(boundary + 2);

      if (raw.startsWith('data:')) {
        let event: ChatEvent | null = null;
        try {
          event = JSON.parse(raw.slice(5).trim()) as ChatEvent;
        } catch {
          event = null; // ignore a malformed event
        }
        if (event) yield event;
      }
      boundary = buffer.indexOf('\n\n');
    }
  }
}

export async function clearChat(sessionId: string): Promise<void> {
  await fetch(`${API_URL}/api/chat/${sessionId}`, { method: 'DELETE' });
}
