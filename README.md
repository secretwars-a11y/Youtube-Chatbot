# Marginalia

Ask questions about a YouTube video. Answers come from its captions, with conversational memory. Captions are fetched automatically (English only); if YouTube blocks the request, which is usual on Vercel, you can paste the transcript.

## Run locally

    python -m venv venv
    venv/bin/pip install -r requirements.txt
    echo "OPENAI_API_KEY=your-key" > .env
    venv/bin/python run_local.py

Open http://127.0.0.1:8000, or use `venv/bin/python chatbot.py` in the terminal.

## Deploy on Vercel

Import the repository (framework preset: Other) and set these environment variables:

- `OPENAI_API_KEY` (required)
- `YOUTUBE_PROXY_URL` (optional): an HTTP proxy, needed if YouTube blocks caption requests from Vercel

The deployed site has no login, so anyone with the URL can spend your OpenAI credit.
