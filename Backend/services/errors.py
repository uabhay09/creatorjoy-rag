def friendly_error(error: Exception) -> str:
    text = str(error)
    low = text.lower()

    # our own validation errors (bad URL etc.) are already written for humans
    if isinstance(error, ValueError):
        return text

    if 'confirm you' in low or 'sign in' in low:
        return 'YouTube blocked the download request. Try again later or use a different video.'
    if 'private' in low or 'no data' in low or 'unavailable' in low:
        return 'This video is private, deleted or not available in this region.'
    if 'resource_exhausted' in low or '429' in low or 'quota' in low:
        return 'The AI service is rate limited right now. Wait a minute and try again.'
    if 'unauthorized' in low or '401' in low or '403' in low or 'api key' in low:
        return 'A service credential is invalid. Check the server configuration.'
    if 'apify' in low or 'actor' in low:
        return 'The scraping service failed for this link. Try again or use another video.'
    return 'Something went wrong while processing this video. Please try another link.'