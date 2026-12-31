"""Step 1a - Indexing (Document Ingestion)"""
import os
import re
from urllib.parse import parse_qs, urlparse

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import CouldNotRetrieveTranscript, NoTranscriptFound, TranscriptsDisabled
from youtube_transcript_api.proxies import GenericProxyConfig

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


class TranscriptError(Exception):
    """A problem that can be shown to the user as-is."""


def extract_video_id(text):
    """Accept either a bare video ID or any common YouTube URL."""
    text = text.strip()
    if VIDEO_ID.fullmatch(text):
        return text

    url = urlparse(text if "://" in text else f"https://{text}")
    host = (url.hostname or "").removeprefix("www.").removeprefix("m.")
    parts = url.path.strip("/").split("/")
    candidate = ""

    if host == "youtu.be":
        candidate = parts[0]
    elif host in ("youtube.com", "music.youtube.com", "youtube-nocookie.com"):
        if parts[0] in ("shorts", "embed", "live") and len(parts) > 1:
            candidate = parts[1]
        else:
            candidate = parse_qs(url.query).get("v", [""])[0]

    if VIDEO_ID.fullmatch(candidate):
        return candidate
    raise TranscriptError("That doesn't look like a YouTube link or video ID.")


def get_transcript(video_id):
    # YouTube often blocks cloud servers, so a deployment can route through a proxy
    proxy = os.getenv("YOUTUBE_PROXY_URL")
    ytt_api = YouTubeTranscriptApi(proxy_config=GenericProxyConfig(http_url=proxy, https_url=proxy) if proxy else None)

    try:
        # If you don’t care which language, this returns the “best” one
        transcript = ytt_api.fetch(video_id, languages=['en'])
        transcript_data = transcript.to_raw_data()

        # Flatten it to plain text
        return " ".join(chunk["text"] for chunk in transcript_data)

    except TranscriptsDisabled:
        raise TranscriptError("No captions available for this video.")
    except NoTranscriptFound:
        raise TranscriptError("This video has no English captions.")
    except CouldNotRetrieveTranscript as error:
        raise TranscriptError(f"Couldn't fetch the transcript ({type(error).__name__}).")
