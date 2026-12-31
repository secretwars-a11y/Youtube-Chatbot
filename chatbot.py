"""The chatbot itself, plus a terminal interface: python chatbot.py"""
from functools import lru_cache

from chain import build_chain
from indexing import build_retriever
from memory import ConversationMemory
from transcript import TranscriptError, extract_video_id, get_transcript


@lru_cache(maxsize=8)
def load_chain(video_id):
    """Index a video once and reuse it while this process stays alive."""
    return build_chain(build_retriever(get_transcript(video_id)))


class VideoChat:
    """One conversation about one video."""

    def __init__(self, video):
        self.video_id = extract_video_id(video)
        self.chain = load_chain(self.video_id)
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
