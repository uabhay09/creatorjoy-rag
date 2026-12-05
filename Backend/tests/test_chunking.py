from services.chunking import chunk_segments


def make_segments(count: int) -> list[dict]:
    return [
        {'start': float(i * 5), 'text': f'This is sentence number {i} of the test transcript.'}
        for i in range(count)
    ]


def test_empty_input_gives_no_chunks():
    assert chunk_segments([]) == []


def test_chunks_respect_max_size():
    chunks = chunk_segments(make_segments(60), max_chars=300, overlap_chars=60)
    assert len(chunks) > 1
    assert all(len(c['text']) <= 300 for c in chunks)


def test_start_times_are_in_order():
    chunks = chunk_segments(make_segments(60), max_chars=300, overlap_chars=60)
    starts = [c['start'] for c in chunks]
    assert starts[0] == 0.0
    assert starts == sorted(starts)


def test_neighbouring_chunks_overlap():
    chunks = chunk_segments(make_segments(60), max_chars=300, overlap_chars=60)
    tail_of_first = chunks[0]['text'][-30:]
    assert tail_of_first in chunks[1]['text']