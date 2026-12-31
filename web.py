"""The JSON API, shared by the local server and Vercel."""
import json
from http.server import BaseHTTPRequestHandler

from chatbot import VideoChat
from transcript import TranscriptError, TranscriptUnavailable


class ApiHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        # Requiring JSON stops other websites from posting here through a visitor's browser
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 2_000_000:
                return self.send_error(413)
            body = json.loads(self.rfile.read(length))
            if body["action"] == "load":
                self.load(str(body["video"]), str(body.get("transcript", "")).strip())
            elif body["action"] == "ask":
                self.ask(str(body["videoId"]), str(body["transcript"]), str(body["question"]).strip()[:2000], body.get("history", []))
            else:
                self.send_error(404)
        except (ValueError, KeyError, TypeError):
            self.send_error(400)

    def open_chat(self, video, transcript):
        """Return a VideoChat, or send the error response and return None."""
        try:
            return VideoChat(video, transcript)
        except TranscriptError as error:
            self.send_json({"error": str(error), "needsTranscript": isinstance(error, TranscriptUnavailable)}, 422)
        except Exception as error:
            self.log_error("load failed: %r", error)
            self.send_json({"error": "Couldn't index this video. Check the server logs for details."}, 500)

    def load(self, video, transcript):
        chat = self.open_chat(video, transcript)
        if chat:
            # Returned so the browser can send it with each question
            self.send_json({"videoId": chat.video_id, "transcript": chat.transcript})

    def ask(self, video, transcript, question, history):
        if not question:
            return self.send_json({"error": "Type a question first."}, 400)
        if not transcript.strip():
            return self.send_json({"error": "The transcript is missing. Load the video again."}, 400)
        turns = [(str(q)[:2000], str(a)[:8000]) for q, a in history[-6:]]
        chat = self.open_chat(video, transcript)
        if chat is None:
            return
        for turn in turns:
            chat.memory.add(*turn)

        # The answer is streamed as one JSON object per line
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            for piece in chat.stream(question):
                self.send_line({"text": piece})
            self.send_line({"done": True})
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser tab was closed mid-answer
        except Exception as error:
            self.log_error("answer failed: %r", error)
            self.send_line({"error": "Something went wrong while answering. Please try again."})

    def send_line(self, data):
        self.wfile.write((json.dumps(data) + "\n").encode())
        self.wfile.flush()

    def send_json(self, data, status=200):
        payload = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
