"""
VoiceGenie — Simplified Intent Recognition & Command Processing Pipeline
B.Tech CSE 2024-28 | System Design Assignment | Q5 Implementation
ITM Skills University | Semester IV
"""

import re
import uuid
import json
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional


# ─────────────────────────────────────────────
# DATA MODELS
# ─────────────────────────────────────────────

@dataclass
class Intent:
    """Represents a classified intent with extracted entities."""
    name: str
    entities: dict
    confidence: float
    raw_text: str


@dataclass
class SessionContext:
    """Maintains conversation state across multiple turns."""
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    language: str = "en"
    last_intent: Optional[str] = None
    last_entities: dict = field(default_factory=dict)
    turn_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)

    def update(self, intent: Intent):
        self.last_intent = intent.name
        self.last_entities = intent.entities
        self.turn_count += 1

    def is_expired(self, timeout_minutes: int = 10) -> bool:
        return (datetime.now() - self.created_at).seconds > timeout_minutes * 60


@dataclass
class VoiceResponse:
    """The final response to be delivered to the user."""
    text: str
    action_taken: str
    success: bool
    data: dict = field(default_factory=dict)


# ─────────────────────────────────────────────
# INTENT RECOGNITION ENGINE
# ─────────────────────────────────────────────

class IntentRecognizer:
    """
    Rule-based intent recognizer with entity extraction.
    In production, replaced by a fine-tuned BERT/NLU model.
    """

    INTENT_PATTERNS = [
        # Alarms & Reminders
        (r"set.*(alarm|reminder).*?(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)", "set_alarm"),
        (r"remind me.*?(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)", "set_reminder"),
        (r"cancel.*(alarm|reminder)", "cancel_alarm"),

        # Music
        (r"play\s+(.*?)(?:\s+by\s+(.+))?$", "play_music"),
        (r"(pause|stop)\s+music", "pause_music"),
        (r"next\s+song|skip", "next_track"),
        (r"volume\s+(up|down|\d+)", "set_volume"),

        # Smart Home
        (r"turn\s+(on|off)\s+(?:the\s+)?(.+)", "control_device"),
        (r"set\s+(?:the\s+)?thermostat\s+to\s+(\d+)", "set_thermostat"),
        (r"lock\s+(?:the\s+)?(.+door|front|back)", "lock_door"),

        # Information
        (r"what.*weather.*in\s+(\w+)", "get_weather"),
        (r"weather.*in\s+(\w+)", "get_weather"),
        (r"what.*time.*(?:in\s+(\w+))?", "get_time"),
        (r"(?:search|find|look up)\s+(.+)", "web_search"),

        # General
        (r"(?:who|what|when|where|why|how)\s+(.+)", "general_query"),
    ]

    def recognize(self, text: str, context: SessionContext) -> Intent:
        """Classify intent and extract entities from transcript."""
        text_lower = text.lower().strip()

        for pattern, intent_name in self.INTENT_PATTERNS:
            match = re.search(pattern, text_lower)
            if match:
                entities = self._extract_entities(intent_name, match, text_lower)
                entities = self._apply_context(entities, context)
                confidence = 0.92
                return Intent(
                    name=intent_name,
                    entities=entities,
                    confidence=confidence,
                    raw_text=text
                )

        return Intent(
            name="general_query",
            entities={"query": text},
            confidence=0.50,
            raw_text=text
        )

    def _extract_entities(self, intent: str, match: re.Match, text: str) -> dict:
        entities = {}
        groups = match.groups()

        if intent == "set_alarm":
            entities["time"] = groups[1] if len(groups) > 1 else None
            entities["date"] = "tomorrow" if "tomorrow" in text else "today"

        elif intent == "play_music":
            entities["song_or_query"] = groups[0].strip() if groups[0] else None
            entities["artist"] = groups[1].strip() if len(groups) > 1 and groups[1] else None

        elif intent == "control_device":
            entities["action"] = groups[0]
            entities["device"] = groups[1].strip() if len(groups) > 1 else None

        elif intent == "set_thermostat":
            entities["temperature"] = groups[0]

        elif intent == "get_weather":
            entities["city"] = groups[0].strip() if groups and groups[0] else None

        elif intent == "general_query":
            entities["query"] = groups[0].strip() if groups and groups[0] else text

        elif intent == "web_search":
            entities["query"] = groups[0].strip()

        elif intent == "set_volume":
            entities["direction_or_level"] = groups[0]

        return entities

    def _apply_context(self, entities: dict, context: SessionContext) -> dict:
        """Fill missing slots from prior conversation context."""
        if "city" in entities and entities["city"] is None:
            if "city" in context.last_entities:
                entities["city"] = context.last_entities["city"]
                entities["context_filled"] = True
        return entities


# ─────────────────────────────────────────────
# SKILL SERVICES
# ─────────────────────────────────────────────

class ReminderService:
    def __init__(self):
        self.reminders = []

    def set_alarm(self, entities: dict, user_id: str) -> VoiceResponse:
        time_str = entities.get("time", "unknown time")
        date_str = entities.get("date", "today")
        reminder = {"id": str(uuid.uuid4()), "user_id": user_id,
                    "time": time_str, "date": date_str, "status": "pending"}
        self.reminders.append(reminder)
        return VoiceResponse(
            text=f"Alarm set for {time_str} {date_str}.",
            action_taken="alarm_created", success=True, data=reminder
        )

    def cancel_alarm(self, entities: dict, user_id: str) -> VoiceResponse:
        cancelled = [r for r in self.reminders if r["user_id"] == user_id]
        self.reminders = [r for r in self.reminders if r["user_id"] != user_id]
        return VoiceResponse(
            text=f"Cancelled {len(cancelled)} alarm(s).",
            action_taken="alarm_cancelled", success=True
        )


class MusicService:
    def play(self, entities: dict) -> VoiceResponse:
        query = entities.get("song_or_query", "your playlist")
        artist = entities.get("artist")
        text = f"Playing {query}" + (f" by {artist}" if artist else "") + "."
        return VoiceResponse(text=text, action_taken="music_started", success=True,
                             data={"query": query, "artist": artist})

    def pause(self) -> VoiceResponse:
        return VoiceResponse(text="Music paused.", action_taken="music_paused", success=True)

    def next_track(self) -> VoiceResponse:
        return VoiceResponse(text="Skipping to next track.", action_taken="track_skipped", success=True)

    def set_volume(self, entities: dict) -> VoiceResponse:
        level = entities.get("direction_or_level", "50")
        return VoiceResponse(text=f"Volume set to {level}.", action_taken="volume_changed", success=True)


class SmartHomeService:
    def __init__(self):
        self.device_states = {}

    def control_device(self, entities: dict) -> VoiceResponse:
        action = entities.get("action", "on")
        device = entities.get("device", "device")
        self.device_states[device] = action
        return VoiceResponse(text=f"Turning {action} the {device}.",
                             action_taken=f"device_{action}", success=True,
                             data={"device": device, "state": action})

    def set_thermostat(self, entities: dict) -> VoiceResponse:
        temp = entities.get("temperature", "22")
        return VoiceResponse(text=f"Thermostat set to {temp} degrees.",
                             action_taken="thermostat_updated", success=True)


class GeneralQAService:
    KNOWLEDGE_BASE = {
        "capital of india": "The capital of India is New Delhi.",
        "capital of france": "The capital of France is Paris.",
        "speed of light": "The speed of light is approximately 299,792 km/s.",
        "boiling point of water": "Water boils at 100°C (212°F) at sea level.",
    }

    def answer(self, entities: dict) -> VoiceResponse:
        query = entities.get("query", "").lower().strip()
        for key, answer in self.KNOWLEDGE_BASE.items():
            if key in query:
                return VoiceResponse(text=answer, action_taken="qa_answered", success=True)
        return VoiceResponse(
            text=f"I found some results for '{entities.get('query', '')}'. Let me search that for you.",
            action_taken="web_search_initiated", success=True
        )


# ─────────────────────────────────────────────
# COMMAND DISPATCHER
# ─────────────────────────────────────────────

class CommandDispatcher:
    """Routes classified intents to the appropriate skill service."""

    def __init__(self):
        self.reminder_service = ReminderService()
        self.music_service = MusicService()
        self.smart_home_service = SmartHomeService()
        self.qa_service = GeneralQAService()

    def dispatch(self, intent: Intent, user_id: str) -> VoiceResponse:
        name = intent.name
        ent = intent.entities

        dispatch_table = {
            "set_alarm":      lambda: self.reminder_service.set_alarm(ent, user_id),
            "set_reminder":   lambda: self.reminder_service.set_alarm(ent, user_id),
            "cancel_alarm":   lambda: self.reminder_service.cancel_alarm(ent, user_id),
            "play_music":     lambda: self.music_service.play(ent),
            "pause_music":    lambda: self.music_service.pause(),
            "next_track":     lambda: self.music_service.next_track(),
            "set_volume":     lambda: self.music_service.set_volume(ent),
            "control_device": lambda: self.smart_home_service.control_device(ent),
            "set_thermostat": lambda: self.smart_home_service.set_thermostat(ent),
            "general_query":  lambda: self.qa_service.answer(ent),
            "web_search":     lambda: self.qa_service.answer(ent),
            "get_weather":    lambda: VoiceResponse(
                                  text=f"Fetching weather for {ent.get('city', 'your location')}...",
                                  action_taken="weather_api_called", success=True),
        }

        handler = dispatch_table.get(name)
        if handler:
            return handler()

        return VoiceResponse(
            text="I'm sorry, I didn't understand that. Could you rephrase?",
            action_taken="fallback", success=False
        )


# ─────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────

class VoiceGeniePipeline:
    """Orchestrates the complete voice processing pipeline."""

    def __init__(self):
        self.recognizer = IntentRecognizer()
        self.dispatcher = CommandDispatcher()
        self.sessions: dict[str, SessionContext] = {}

    def get_or_create_session(self, session_id: str, user_id: str) -> SessionContext:
        if session_id not in self.sessions or self.sessions[session_id].is_expired():
            self.sessions[session_id] = SessionContext(session_id=session_id, user_id=user_id)
        return self.sessions[session_id]

    def process(self, transcript: str, session_id: str, user_id: str) -> dict:
        """Main entry point — takes transcript, returns response dict."""
        context = self.get_or_create_session(session_id, user_id)
        intent = self.recognizer.recognize(transcript, context)
        context.update(intent)
        response = self.dispatcher.dispatch(intent, user_id)

        return {
            "session_id": session_id,
            "turn": context.turn_count,
            "transcript": transcript,
            "intent": intent.name,
            "entities": intent.entities,
            "confidence": intent.confidence,
            "response": response.text,
            "action": response.action_taken,
            "success": response.success,
        }


# ─────────────────────────────────────────────
# INTERACTIVE + DEMO MODE
# ─────────────────────────────────────────────

def run_demo(pipeline: VoiceGeniePipeline, session_id: str, user_id: str):
    """Run a fixed set of demo inputs to show the pipeline in action."""
    test_inputs = [
        "Set an alarm for 7 AM tomorrow",
        "Play Shape of You by Ed Sheeran",
        "Turn on the living room lights",
        "What is the capital of India?",
        "Set the thermostat to 22",
        "Pause music",
        "What's the weather in Mumbai?",
        "What about tomorrow?",
    ]

    print("\n  Running demo inputs...\n")
    for user_input in test_inputs:
        _print_result(pipeline.process(user_input, session_id, user_id))


def run_interactive(pipeline: VoiceGeniePipeline, session_id: str, user_id: str):
    """Interactive REPL — type commands, get responses."""
    print("\n  Type your voice commands below (or 'quit' to exit, 'demo' to run demo)\n")
    print("  Try: 'play despacito', 'turn off the fan', 'set alarm for 9pm', 'what is gravity'\n")

    while True:
        try:
            user_input = input("  You > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n  Goodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "bye"):
            print("\n  Goodbye!\n")
            break
        if user_input.lower() == "demo":
            run_demo(pipeline, session_id, user_id)
            continue
        if user_input.lower() == "help":
            print("\n  Example commands:")
            print("    Set an alarm for 6 AM tomorrow")
            print("    Play Blinding Lights by The Weeknd")
            print("    Turn on the bedroom lights")
            print("    Turn off the fan")
            print("    Set the thermostat to 24")
            print("    What is the speed of light?")
            print("    What's the weather in Delhi?")
            print("    Pause music  /  Skip  /  Volume up")
            print("    demo   — run built-in demo batch")
            print("    quit   — exit\n")
            continue

        _print_result(pipeline.process(user_input, session_id, user_id))


def _print_result(result: dict):
    print(f"\n  Intent      : {result['intent']}  (confidence: {result['confidence']:.2f})")
    print(f"  Entities    : {json.dumps(result['entities'])}")
    print(f"  VoiceGenie  : {result['response']}")
    print(f"  {'─' * 55}")


if __name__ == "__main__":
    pipeline = VoiceGeniePipeline()
    session_id = "sess-interactive-001"
    user_id    = "user-42"

    print("=" * 65)
    print("  VoiceGenie — Interactive Command Processing")
    print("  B.Tech CSE 2024-28 | System Design Assignment")
    print("=" * 65)
    print("  Type 'help' to see example commands, 'demo' for a demo run.")

    run_interactive(pipeline, session_id, user_id)
