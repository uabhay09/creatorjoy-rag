from services import vector_store
from services.embeddings import embed_query, embed_texts
from services.models import VideoData

vector_store.ensure_collection()

video = VideoData(
    platform='youtube', video_id='test123', url='https://youtu.be/test123',
    title='Test video about cooking pasta', creator='Chef Test',
    views=1200, likes=90, comments=7, published='2026-01-01',
    transcript_source='native',
)
metadata_text = 'Title: Test video about cooking pasta\nCreator: Chef Test\nViews: 1,200'
chunks = [
    {'text': 'First boil water with plenty of salt, then add the spaghetti.', 'start': 0.0},
    {'text': 'For the sauce, fry garlic in olive oil and add tomatoes.', 'start': 45.0},
    {'text': 'Finally, mix pasta and sauce and top with fresh basil.', 'start': 90.0},
]

vectors = embed_texts([metadata_text] + [c['text'] for c in chunks])
count = vector_store.store_video(video, metadata_text, vectors[0], chunks, vectors[1:])
print('stored points:', count)

hits = vector_store.search(embed_query('How do I make the sauce?'), ['test123'], limit=2)
for h in hits:
    print(round(h['score'], 3), h['type'], h['start'], h['text'][:60])

print('metadata:', vector_store.get_metadata_points(['test123'])[0]['views'], 'views')
print('videos listed:', [v['video_id'] for v in vector_store.list_videos()])

#vector_store.delete_video('test123')
print('exists after delete:', vector_store.video_exists('test123'))