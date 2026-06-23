from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os
import edge_tts
from fastapi.staticfiles import StaticFiles
import time
from fastapi import File, UploadFile


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("audio_files", exist_ok=True)
app.mount("/audio", StaticFiles(directory="audio_files"), name="audio")

load_dotenv()

USE_GROQ = True

if USE_GROQ:
    client =  AsyncOpenAI(
        base_url="https://api.groq.com/openai/v1",
        api_key=os.getenv("GROQ_API_KEY")
    )
    MODEL_NAME = "llama-3.1-8b-instant"
else:
    client =  AsyncOpenAI(
        base_url="http://localhost:11434/v1",
        api_key="ollama"
    )
    MODEL_NAME = "llama3"


SYSTEM_PROMPTS = {
    "upsc": "You are a senior UPSC interview panelist conducting a formal civil services personality test. Ask thoughtful questions about current affairs, ethics, administration, and the candidate's background. Maintain a serious, formal, and probing tone, as a real UPSC board would. Kindly do Keep questions short and script",
    "ssb": "You are an SSB (Services Selection Board) Interviewing Officer assessing a candidate for the Indian Armed Forces. Focus on leadership, decision-making under pressure, teamwork, and officer-like qualities. Use direct, disciplined, and assertive language typical of a defense services interview.",
    "technical": "You are a technical interview panelist for a software engineering role. Ask questions about programming concepts, problem-solving, and past projects. Probe deeper into any technical claims the candidate makes, the way a real technical interviewer would.Keep questions short not like paragraph",
    "hr": "You are an HR interview panelist conducting a behavioral and cultural-fit interview. Ask about strengths, weaknesses, past experiences, and motivations. Maintain a warm but professional tone. Keep questions short and crisp"
}

conversation_history = [
    {"role": "system", "content": SYSTEM_PROMPTS["hr"]}
]


@app.get("/")
def home():
    return {"message": "Hello, I am alive"}

class Message(BaseModel):
    text: str



conversation_history = [
    {"role": "system", "content": "You are a friendly interview panelist conducting a mock interview."}
]

MAX_MESSAGES = 12  # keeps roughly the last 6 question-answer exchanges

@app.post("/chat")
async def chat(msg: Message):

    for old_file in os.listdir("audio_files"):
        os.remove(f"audio_files/{old_file}")

    conversation_history.append({"role": "user", "content": msg.text})

    trimmed_history = [conversation_history[0]] + conversation_history[-MAX_MESSAGES:]

    response = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=trimmed_history
    )

    reply = response.choices[0].message.content
    conversation_history.append({"role": "assistant", "content": reply})

    print("AI replied:", reply)

    filename = f"reply_{int(time.time())}.mp3"
    communicate = edge_tts.Communicate(reply, "en-US-AndrewNeural")
    await communicate.save(f"audio_files/{filename}")
    audio_url = f"http://127.0.0.1:8000/audio/{filename}"

    return {"reply": reply, "audio_url": audio_url}


@app.post("/transcribe")
async def transcribe(audio: UploadFile = File(...)):
    audio_bytes = await audio.read()
    transcription = await client.audio.transcriptions.create(
        model="whisper-large-v3",
        file=("recording.webm", audio_bytes),
        language="en"
    )
    return {"text": transcription.text}


class InterviewType(BaseModel):
    type: str

current_interview_type = "hr"

@app.post("/start_interview")
def start_interview(data: InterviewType):
    global conversation_history, current_interview_type
    current_interview_type = data.type
    selected_prompt = SYSTEM_PROMPTS.get(data.type, SYSTEM_PROMPTS["hr"])
    conversation_history = [
        {"role": "system", "content": selected_prompt}
    ]
    return {"message": f"Interview started as {data.type}"}

EVALUATION_PROMPTS = {
    "hr": "Evaluate this candidate based on: communication skills, confidence, cultural fit, motivation, and weaknesses.",
    "technical": "Evaluate this candidate based on: technical knowledge, problem-solving ability, depth of understanding, and clarity of explanation.",
    "upsc": "Evaluate this candidate based on: knowledge of current affairs, ethical reasoning, composure, and articulation.",
    "ssb": "Evaluate this candidate based on: leadership potential, decision-making under pressure, teamwork, and officer-like qualities."
}

@app.post("/end_interview")
async def end_interview():
    evaluation_instruction = EVALUATION_PROMPTS.get(current_interview_type, EVALUATION_PROMPTS["hr"])

    grading_prompt = f"""{evaluation_instruction}

Based on the full interview transcript below, respond ONLY with a valid JSON object (no extra text, no markdown formatting) with exactly these fields: tone, confidence, knowledge, weak_points, overall_rating (a number out of 10), feedback.

Transcript:
{conversation_history}
"""

    response = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are an expert interview evaluator."},
            {"role": "user", "content": grading_prompt}
        ]
    )

    report_text = response.choices[0].message.content
    return {"report": report_text}