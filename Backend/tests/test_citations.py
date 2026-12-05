from services import llm
from services.llm import NO_ANSWER, is_grounded, resolve_citations

CONTEXTS = [
    {'type': 'metadata', 'video_id': 'abc', 'platform': 'youtube', 'title': 'T',
     'url': 'https://youtu.be/abc', 'text': 'Views: 10', 'start': 0},
    {'type': 'transcript', 'video_id': 'abc', 'platform': 'youtube', 'title': 'T',
     'url': 'https://youtu.be/abc', 'text': 'Boil the water.', 'start': 75},
]


def test_labels_map_to_real_sources():
    sources = resolve_citations('It has 10 views [S1]. Boil water first [S2].', CONTEXTS)
    assert [s['type'] for s in sources] == ['metadata', 'transcript']
    assert sources[1]['timestamp'] == '1:15'
    assert sources[1]['link'].endswith('&t=75s')


def test_unknown_labels_are_ignored():
    assert resolve_citations('Made up claim [S9].', CONTEXTS) == []


def test_repeated_label_is_returned_once():
    assert len(resolve_citations('A [S1]. B [S1].', CONTEXTS)) == 1


def test_grounding_flag():
    assert is_grounded(NO_ANSWER, [])
    assert not is_grounded('An uncited claim.', [])
    assert is_grounded('Cited [S1].', resolve_citations('Cited [S1].', CONTEXTS))


def _fake_client(stream_factory):
    class FakeModels:
        def generate_content_stream(self, **kwargs):
            return stream_factory()

    class FakeClient:
        models = FakeModels()

    return FakeClient()


def test_empty_model_response_becomes_fallback(monkeypatch):
    class EmptyChunk:
        text = None

    monkeypatch.setattr(llm, 'client', _fake_client(lambda: iter([EmptyChunk()])))
    assert ''.join(llm.stream_answer('q', CONTEXTS, [])) == NO_ANSWER


def test_blocked_chunk_does_not_crash(monkeypatch):
    class BlockedChunk:
        @property
        def text(self):
            raise ValueError('response was blocked')

    monkeypatch.setattr(llm, 'client', _fake_client(lambda: iter([BlockedChunk()])))
    assert ''.join(llm.stream_answer('q', CONTEXTS, [])) == NO_ANSWER


def test_api_failure_becomes_service_error(monkeypatch):
    def boom():
        raise RuntimeError('network down')

    monkeypatch.setattr(llm, 'client', _fake_client(boom))
    assert ''.join(llm.stream_answer('q', CONTEXTS, [])) == llm.SERVICE_ERROR