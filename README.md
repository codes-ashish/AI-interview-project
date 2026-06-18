# AI Voice Interview Platform

A full-stack AI-powered mock interview simulator that conducts realistic, voice-based interviews for UPSC, SSB, Technical, and HR panels — then generates a structured evaluation report at the end of each session.

## Features

- **Voice-based conversation**: speak your answers naturally, hear the AI panelist respond in a realistic voice
- **Multiple interview personas**: choose between UPSC, SSB, Technical, or HR panel styles, each with its own system prompt and tone
- **Context-aware follow-up questions**: the AI remembers the conversation so far and asks relevant follow-ups, using a sliding context window to keep response times fast
- **Automated evaluation report**: at the end of a session, the AI generates a scorecard covering tone, confidence, knowledge, weak points, and an overall rating, tailored to the selected interview type
- **Dual inference support**: runs on Groq's cloud API for speed, or fully offline using a local Ollama + Llama 3 model, switchable with a single config flag

## Tech Stack

- **Backend**: FastAPI (Python)
- **LLM inference**: Groq API (Llama 3.1 8B) or local Ollama (Llama 3)
- **Speech-to-text**: Groq-hosted Whisper large-v3
- **Text-to-speech**: edge-tts (Microsoft neural voices)
- **Frontend**: Vanilla HTML, CSS, JavaScript (MediaRecorder API for audio capture)

## How It Works

1. The user selects an interview type and starts the session, which sets the AI's persona via a system prompt.
2. Spoken answers are recorded in the browser, sent to the backend, and transcribed via Whisper.
3. The transcribed text is sent to the LLM along with recent conversation history, which generates the next question or follow-up.
4. The AI's reply is converted to speech and played back automatically.
5. At the end of the session, the full transcript is sent to the LLM with a separate evaluation prompt, returning a structured performance report.

## Setup

1. Clone the repository and navigate into it:

   git clone https://github.com/codes-ashish/AI-interview-project.git
   cd AI-interview-project

2. Create and activate a virtual environment:

   python -m venv venv
   venv\Scripts\activate

3. Install dependencies:

   pip install -r requirements.txt

4. Create a `.env` file in the project root with your Groq API key:

   GROQ_API_KEY=your_key_here

   Get a free key at console.groq.com.

5. Start the backend:

   uvicorn main:app --reload

6. Open `index.html` in Chrome or Edge.

## Running Fully Offline (Optional)

To use a local model instead of Groq, install Ollama, pull a model with `ollama pull llama3`, and set `USE_GROQ = False` in `main.py`. Note: voice transcription currently requires Groq's Whisper API and isn't available in fully offline mode.

## Future Improvements

- Per-user profiles with persistent history (SQLite)
- Local, fully offline text-to-speech and speech-to-text options
- Streaming responses for lower perceived latency