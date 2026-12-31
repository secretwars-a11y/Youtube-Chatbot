"""The chatbot itself, plus a terminal interface: python chatbot.py"""
from functools import lru_cache

from chain import build_chain
from indexing import build_retriever
from memory import ConversationMemory
from transcript import TranscriptError, clean_transcript, extract_video_id, get_transcript

MAX_TRANSCRIPT = 400_000  # characters, several hours of speech


@lru_cache(maxsize=8)
def load_chain(transcript):
    """Index a transcript once and reuse it while this process stays alive."""
    return build_chain(build_retriever(transcript))


class VideoChat:
    """One conversation about one video."""

    def __init__(self, video, transcript=None):
        """Captions are fetched from YouTube unless a transcript is supplied."""
        self.video_id = extract_video_id(video)
        self.transcript = clean_transcript(transcript) if transcript else get_transcript(self.video_id)
        if not self.transcript:
            raise TranscriptError("The transcript is empty.")
        if len(self.transcript) > MAX_TRANSCRIPT:
            raise TranscriptError("This transcript is too long. Try a shorter video.")
        self.chain = load_chain(self.transcript)
        self.memory = ConversationMemory()

    def stream(self, question):
        """Yield the answer piece by piece, then remember the exchange."""
        answer = ""
        for piece in self.chain.stream({'question': question, 'chat_history': self.memory.as_text()}):
            answer += piece
            yield piece
        self.memory.add(question, answer)


def main():
    try:
        chat = VideoChat(input("Enter YouTube video ID or URL: "))
    except TranscriptError as error:
        raise SystemExit(str(error))

    print("Ask anything about the video. Press Enter on an empty line to quit.")
    while question := input("\nWhat is your question? ").strip():
        for piece in chat.stream(question):
            print(piece, end="", flush=True)
        print()


if __name__ == "__main__":
    main()
