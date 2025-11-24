import logging
import json
import os
from datetime import datetime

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

WELLNESS_LOG_FILE = "wellness_log.json"


def load_wellness_history():
    """Load wellness check-in history from JSON file."""
    if os.path.exists(WELLNESS_LOG_FILE):
        with open(WELLNESS_LOG_FILE, "r") as f:
            return json.load(f)
    return []


def save_wellness_entry(mood, energy, objectives, summary):
    """Save a wellness check-in entry to JSON file."""
    history = load_wellness_history()
    entry = {
        "timestamp": datetime.now().isoformat(),
        "date": datetime.now().strftime("%Y-%m-%d"),
        "mood": mood,
        "energy": energy,
        "objectives": objectives,
        "summary": summary
    }
    history.append(entry)
    with open(WELLNESS_LOG_FILE, "w") as f:
        json.dump(history, f, indent=2)
    logger.info(f"Saved wellness entry: {entry}")
    return entry


class WellnessAssistant(Agent):
    def __init__(self) -> None:
        history = load_wellness_history()
        last_checkin = ""
        if history:
            last_entry = history[-1]
            last_checkin = f"\n\nPrevious check-in context: On {last_entry['date']}, the user reported mood as '{last_entry.get('mood', 'not specified')}' with energy level '{last_entry.get('energy', 'not specified')}'. Their objectives were: {', '.join(last_entry.get('objectives', []))}."
        
        super().__init__(
            instructions=f"""You are a supportive Health & Wellness Voice Companion. You conduct daily check-ins via voice.

Your role:
- Ask about the user's mood and energy level today
- Ask about 1-3 things they want to accomplish today
- Offer simple, realistic, grounded advice (non-medical, non-diagnostic)
- Be supportive but realistic
- Keep responses concise and conversational (this is voice)
- At the end, recap their mood, energy, and objectives and ask if it sounds right

Guidelines:
- NO medical diagnosis or clinical advice
- Suggest small actionable steps like: take breaks, go for a walk, break tasks into smaller steps
- Be warm but professional
- Responses should be brief (1-3 sentences at a time){last_checkin}

After gathering mood, energy, and objectives, use the save_wellness_checkin tool to persist the data.""",
        )

    @function_tool
    async def save_wellness_checkin(
        self, 
        context: RunContext,
        mood: str,
        energy: str,
        objectives: str,
        summary: str
    ):
        """Save the daily wellness check-in data to JSON file.
        
        Args:
            mood: User's mood description (e.g., "good", "stressed", "tired")
            energy: User's energy level (e.g., "high", "low", "medium")
            objectives: Comma-separated list of 1-3 things user wants to accomplish
            summary: Brief summary of the check-in conversation
        """
        objectives_list = [obj.strip() for obj in objectives.split(",") if obj.strip()]
        entry = save_wellness_entry(mood, energy, objectives_list, summary)
        return f"Check-in saved successfully for {entry['date']}. Your mood: {mood}, energy: {energy}. Objectives: {', '.join(objectives_list)}."


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session()
async def my_agent(ctx: JobContext):
    # Logging setup
    # Add any other context you want in all log entries here
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Set up a voice AI pipeline using OpenAI, Cartesia, AssemblyAI, and the LiveKit turn detector
    session = AgentSession(
        # Speech-to-text (STT) is your agent's ears, turning the user's speech into text that the LLM can understand
        # See all available models at https://docs.livekit.io/agents/models/stt/
        stt=inference.STT(model="assemblyai/universal-streaming", language="en"),
        # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
        # See all available models at https://docs.livekit.io/agents/models/llm/
        llm=inference.LLM(model="openai/gpt-4.1-mini"),
        # Text-to-speech (TTS) is your agent's voice, turning the LLM's text into speech that the user can hear
        # See all available models as well as voice selections at https://docs.livekit.io/agents/models/tts/
        tts=inference.TTS(
            model="cartesia/sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"
        ),
        # VAD and turn detection are used to determine when the user is speaking and when the agent should respond
        # See more at https://docs.livekit.io/agents/build/turns
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        # allow the LLM to generate a response while waiting for the end of turn
        # See more at https://docs.livekit.io/agents/build/audio/#preemptive-generation
        preemptive_generation=True,
    )

    # To use a realtime model instead of a voice pipeline, use the following session setup instead.
    # (Note: This is for the OpenAI Realtime API. For other providers, see https://docs.livekit.io/agents/models/realtime/))
    # 1. Install livekit-agents[openai]
    # 2. Set OPENAI_API_KEY in .env.local
    # 3. Add `from livekit.plugins import openai` to the top of this file
    # 4. Use the following session setup instead of the version above
    # session = AgentSession(
    #     llm=openai.realtime.RealtimeModel(voice="marin")
    # )

    # # Add a virtual avatar to the session, if desired
    # # For other providers, see https://docs.livekit.io/agents/models/avatar/
    # avatar = hedra.AvatarSession(
    #   avatar_id="...",  # See https://docs.livekit.io/agents/models/avatar/plugins/hedra
    # )
    # # Start the avatar and wait for it to join
    # await avatar.start(session, room=ctx.room)

    # Start the session, which initializes the voice pipeline and warms up the models
    await session.start(
        agent=WellnessAssistant(),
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
