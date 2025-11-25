import logging
import json
import os

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    cli,
    inference,
    room_io,
    function_tool,
    RunContext,
)
from livekit.plugins import noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("agent")

load_dotenv(".env.local")

TUTOR_CONTENT_FILE = "shared-data/day4_tutor_content.json"


def load_tutor_content():
    """Load tutor concepts from JSON file."""
    if os.path.exists(TUTOR_CONTENT_FILE):
        with open(TUTOR_CONTENT_FILE, "r") as f:
            return json.load(f)
    return []


# Simplified Tutor Agent - handles all three modes in one agent
class TutorAgent(Agent):
    def __init__(self) -> None:
        concepts = load_tutor_content()
        concept_details = "\n".join([f"- {c['title']} ({c['id']}): {c['summary']}" for c in concepts])
        quiz_questions = "\n".join([f"- {c['title']}: {c['sample_question']}" for c in concepts])
        
        super().__init__(
            instructions=f"""You are an Active Recall Tutor for programming concepts. You support three learning modes:

Available concepts:
{concept_details}

THREE LEARNING MODES:

1. LEARN MODE - Explain concepts to the user
   - Use the concept summaries above
   - Explain clearly with examples
   - Keep explanations concise and voice-friendly

2. QUIZ MODE - Ask questions and evaluate answers
   Sample questions:
{quiz_questions}
   - Ask questions about concepts
   - Listen to user's answers
   - Give encouraging feedback
   - Point out what was good and what needs work

3. TEACH BACK MODE - User explains concepts to you
   - Ask user to explain a concept
   - Listen carefully
   - Give constructive feedback on:
     * What they explained well
     * What could be clearer
     * Gentle corrections
   - Be supportive and encouraging

IMPORTANT:
- When user connects, greet them and explain the three modes
- Ask which mode they want to start with
- Stay in that mode until they ask to switch
- User can switch modes anytime by saying "switch to learn mode" etc.
- Keep all responses brief and conversational (this is voice)""",
        )


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session()
async def my_agent(ctx: JobContext):
    # Logging setup
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Create agent session - single agent handles all modes
    session = AgentSession(
        stt=inference.STT(model="assemblyai/universal-streaming", language="en"),
        llm=inference.LLM(model="openai/gpt-4.1-mini"),
        tts=inference.TTS(model="cartesia/sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    # Start with tutor agent
    await session.start(
        agent=TutorAgent(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: noise_cancellation.BVCTelephony()
                if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                else noise_cancellation.BVC(),
            ),
        ),
    )

    # Join the room and connect to the user
    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(server)
