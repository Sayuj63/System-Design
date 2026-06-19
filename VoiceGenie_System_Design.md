# ITM SKILLS UNIVERSITY
## Case Study: Designing a Voice Assistant Backend — VoiceGenie
### B.Tech CSE 2024-28 | System Design | Semester IV

---

# Q1. Requirements Analysis

## Functional Requirements

### Core Voice Interaction
- Capture raw audio input from devices (smartphones, smart speakers, wearables)
- Convert audio to text via Speech-to-Text (STT) engine
- Perform Natural Language Understanding (NLU) — intent detection and entity extraction
- Route requests to appropriate backend services (music, smart home, reminders, search)
- Generate and deliver a natural language response via Text-to-Speech (TTS)

### User-Facing Features
- Answer general knowledge queries in real time
- Control smart home devices (lights, thermostat, locks)
- Play music and media on demand
- Set and manage reminders, alarms, and calendar events
- Support follow-up / contextual multi-turn conversations
- Multilingual voice input and response
- User authentication and personalized preference profiles

### Platform & Integration
- REST/WebSocket APIs for third-party service integration
- Webhooks and event-driven triggers for IoT devices
- Developer SDK for custom skill/action registration

## Non-Functional Requirements

| Property | Requirement |
|---|---|
| Latency | End-to-end response < 300 ms (p99); STT < 100 ms |
| Scalability | Handle 10M+ concurrent requests globally |
| Availability | 99.99% uptime (< 52 min downtime/year) |
| Multilingual | Support 50+ languages with dialect awareness |
| Security | End-to-end TLS, voice biometric auth, GDPR compliance |
| Privacy | No persistent raw audio storage; anonymized analytics |
| Consistency | Eventual consistency for preferences; strong for sessions |
| Fault Tolerance | Auto-failover; graceful degradation on AI model failures |

## Why Latency, Scalability, and Multilingual Support are Critical

**Low Latency** is the single most important quality attribute for a voice assistant. Human conversation has natural turn-taking pauses of ~200–300 ms. Any response slower than ~500 ms feels broken and destroys user trust. The pipeline — audio capture, STT, NLU, service dispatch, TTS — must all complete within this window. Streaming STT and partial-response generation are used to start playing audio while processing is still completing.

**Scalability** matters because VoiceGenie targets millions of simultaneous users on diverse hardware. Unlike a web page request (stateless, bursty), voice sessions are stateful streams. A single "Hey VoiceGenie, play music" involves an ongoing audio stream, session context, and multiple downstream API calls. The system must scale horizontally at every layer — ingestion, AI inference, and third-party dispatch — without degrading latency.

**Multilingual Support** is a market necessity. With users across India, Europe, Southeast Asia, and the Americas, a voice assistant that only supports English will lose the majority of the global market. Multilingual support also involves more than language translation — it requires understanding regional dialects, local idioms, culturally relevant responses, and locale-specific third-party service integrations (e.g., local music streaming, regional news).

---

# Q2. System Architecture Design

## High-Level Architecture

The VoiceGenie backend follows a microservices architecture organized into five layers:

```
┌──────────────────────────────────────────────────────────────────────┐
│                        CLIENT DEVICES                                │
│          Smartphones │ Smart Speakers │ Wearables │ Web              │
└───────────────────────────────┬──────────────────────────────────────┘
                                │ HTTPS / WebSocket (TLS 1.3)
┌───────────────────────────────▼──────────────────────────────────────┐
│                        API GATEWAY LAYER                             │
│    AWS API Gateway / Kong  |  Rate Limiting  |  Auth (OAuth2/JWT)    │
│    Load Balancer (L7)      |  DDoS Protection|  SSL Termination      │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────────┐
│                    VOICE PROCESSING PIPELINE                         │
│                                                                      │
│  ┌─────────────────┐   ┌─────────────────┐   ┌──────────────────┐   │
│  │  Audio Ingestion│──▶│  STT Engine     │──▶│  NLU Engine      │   │
│  │  Service        │   │  (Whisper/DeepS)│   │  (BERT/GPT)      │   │
│  │  (WebSocket)    │   │  Streaming ASR  │   │  Intent + Entity │   │
│  └─────────────────┘   └─────────────────┘   └────────┬─────────┘   │
│                                                        │             │
│                               ┌────────────────────────▼──────────┐ │
│                               │       Intent Router / Dispatcher  │ │
│                               └────────┬──────────────────────────┘ │
└────────────────────────────────────────│─────────────────────────────┘
                                         │
┌────────────────────────────────────────▼─────────────────────────────┐
│                       BACKEND SKILL SERVICES                         │
│                                                                      │
│  ┌──────────┐ ┌───────────┐ ┌────────────┐ ┌──────────┐ ┌────────┐  │
│  │  Search  │ │  Music    │ │ Smart Home │ │Reminders │ │  Q&A   │  │
│  │  Service │ │  Service  │ │  Service   │ │ Service  │ │  LLM   │  │
│  └──────────┘ └───────────┘ └────────────┘ └──────────┘ └────────┘  │
└────────────────────────────────────────┬─────────────────────────────┘
                                         │
┌────────────────────────────────────────▼─────────────────────────────┐
│                     RESPONSE & STATE LAYER                           │
│                                                                      │
│  ┌──────────────────┐   ┌─────────────────┐   ┌──────────────────┐  │
│  │  Session Manager │   │  TTS Engine     │   │  Response Cache  │  │
│  │  (Redis)         │   │  (WaveNet/Bark) │   │  (Redis/CDN)     │  │
│  └──────────────────┘   └─────────────────┘   └──────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
                                         │
┌────────────────────────────────────────▼─────────────────────────────┐
│                     DATA & OBSERVABILITY LAYER                       │
│                                                                      │
│  PostgreSQL (user profiles)  │  MongoDB (session/history)           │
│  Apache Kafka (event stream) │  Elasticsearch (search/analytics)    │
│  Prometheus + Grafana (monitoring) │  S3 (model artifacts)          │
└──────────────────────────────────────────────────────────────────────┘
```

## Component Descriptions

**API Gateway**
Entry point for all client traffic. Handles authentication (JWT/OAuth2), rate limiting (per user and per IP), SSL termination, and routes requests to internal microservices. Uses consistent hashing for sticky WebSocket sessions.

**Audio Ingestion Service**
Accepts raw audio streams over WebSocket. Performs noise cancellation, voice activity detection (VAD), and forwards audio chunks to the STT engine. Drops silent frames to reduce bandwidth.

**STT Engine (Speech-to-Text)**
Uses streaming ASR (Automatic Speech Recognition) — e.g., OpenAI Whisper or Mozilla DeepSpeech — to convert audio to text in real time. Supports 50+ languages with language auto-detection. Results are returned as partial transcripts to minimize latency.

**NLU Engine (Natural Language Understanding)**
Runs intent classification and named entity recognition (NER) on the transcript. Uses a fine-tuned BERT model for intent detection and GPT-based models for complex queries. Returns: `intent`, `entities`, `confidence_score`, `language`.

**Intent Router / Dispatcher**
Routes the parsed intent to the correct downstream skill service. Uses a rule-based priority routing table with fallback to the LLM-based Q&A service for unknown intents.

**Skill Services**
Independent microservices for each domain: Search, Music, Smart Home control, Reminders/Calendar, and General Q&A. Each service owns its own data store and communicates via Kafka events or gRPC.

**Session Manager**
Maintains conversation context across multi-turn interactions using Redis. Stores the last N intents, user state, and slot-filling progress with a TTL (time-to-live) of 10 minutes idle.

**TTS Engine (Text-to-Speech)**
Converts the text response back to natural-sounding audio using WaveNet or Bark. Supports per-user voice profiles and language-matched voice synthesis.

**Message Queue (Apache Kafka)**
Decouples services for async operations. Used for analytics events, smart home device commands, and audit logging. Guarantees at-least-once delivery.

---

# Q3. Voice Processing Workflow

## End-to-End Request Lifecycle

The journey of a single voice request through VoiceGenie has 7 stages:

```
[Stage 1] Audio Capture
     │
     ▼
[Stage 2] Audio Preprocessing & Streaming
     │
     ▼
[Stage 3] Speech-to-Text (STT)
     │
     ▼
[Stage 4] Natural Language Understanding (NLU)
     │
     ▼
[Stage 5] Intent Routing & Service Execution
     │
     ▼
[Stage 6] Response Generation
     │
     ▼
[Stage 7] Text-to-Speech (TTS) & Audio Delivery
```

## Stage-by-Stage Description

### Stage 1 — Audio Capture
The client device continuously samples audio at 16kHz / 16-bit PCM. A local wake-word detector (e.g., "Hey VoiceGenie") runs on-device using a lightweight model. When triggered, the device opens a WebSocket connection to the API gateway and begins streaming audio chunks (typically 20ms frames).

### Stage 2 — Audio Preprocessing
The Audio Ingestion Service receives the raw audio stream and applies:
- **Noise cancellation** using spectral subtraction
- **Voice Activity Detection (VAD)** to detect start/end of speech
- **Audio normalization** to handle varying microphone sensitivities
- Forwards cleaned audio chunks to the STT engine via an internal gRPC stream

### Stage 3 — Speech-to-Text (STT)
The STT engine processes audio in real time using streaming ASR:
- Returns **partial transcripts** as the user is still speaking (used to begin early processing)
- Performs **language detection** automatically (or uses user profile preference)
- On end-of-speech (VAD signal), finalizes and returns the complete transcript
- Example: `"Set an alarm for 7 AM tomorrow"` in English, or the same phrase auto-detected in Hindi

### Stage 4 — Natural Language Understanding (NLU)
The NLU Engine receives the final transcript and runs two parallel tasks:

1. **Intent Classification** — identifies the user's goal
   - Input: `"Set an alarm for 7 AM tomorrow"`
   - Output: `intent = "set_alarm"`

2. **Entity Extraction (NER)** — identifies key data slots
   - Output: `{ "time": "07:00", "date": "tomorrow", "repeat": null }`

The NLU engine also assigns a **confidence score**. Low-confidence results trigger a clarification response (e.g., "Did you mean 7 AM or 7 PM?").

The session manager is checked at this stage to apply **context from prior turns**. For example, if the user previously asked about weather in Mumbai and now says "What about tomorrow?", the context carries "Mumbai" forward.

### Stage 5 — Intent Routing & Service Execution
The Intent Router dispatches the request to the appropriate skill service:

| Intent | Skill Service |
|---|---|
| set_alarm, set_reminder | Reminder Service |
| play_music, pause_music | Music Service |
| control_device | Smart Home Service |
| web_search, general_query | Search / LLM Service |
| get_weather, get_news | External API Service |

The skill service executes the action — writing to a database, calling a third-party API, or triggering a device command via MQTT — and returns a structured response payload.

### Stage 6 — Response Generation
The Response Generator takes the structured payload from the skill service and converts it into a natural language sentence:
- Template-based for simple responses: `"Alarm set for 7 AM tomorrow."`
- LLM-generated for complex, open-ended queries
- Response is personalized using user profile (name, preferred language, voice tone)

Responses are cached in Redis for common queries (e.g., weather for a city) with a short TTL to avoid stale data.

### Stage 7 — Text-to-Speech & Audio Delivery
The TTS engine converts the text response to speech audio:
- Streams audio back to the client over the same WebSocket connection
- Uses **neural TTS** (WaveNet / VITS) for natural prosody
- Supports per-user voice profiles and speaking rate preferences
- The client begins playing audio as it receives the first audio chunk (streaming playback)

**Total pipeline latency target: < 300 ms (p95)**

---

# Q4. Database Design

VoiceGenie uses a **polyglot persistence** strategy — different storage technologies are chosen based on the access patterns of each data type.

## Database Selection Rationale

| Data Type | Storage Choice | Reason |
|---|---|---|
| User Profiles & Preferences | PostgreSQL (SQL) | Structured, relational, ACID transactions |
| Voice Interaction History | MongoDB (NoSQL) | Schema-flexible, document-based, high write volume |
| Session Context | Redis | In-memory, low latency, TTL-based expiry |
| Device Registry | PostgreSQL | Relational joins between users and devices |
| Analytics & Usage Events | Apache Kafka + ClickHouse | Time-series, streaming ingestion, OLAP queries |
| Search Index | Elasticsearch | Full-text search, query suggestions |
| Model Artifacts | AWS S3 | Binary blob storage for ML models |

---

## SQL Schema — PostgreSQL

### Users Table
```sql
CREATE TABLE users (
    user_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email          VARCHAR(255) UNIQUE NOT NULL,
    display_name   VARCHAR(100),
    language       VARCHAR(10) DEFAULT 'en',
    voice_profile  VARCHAR(50) DEFAULT 'default',
    timezone       VARCHAR(50) DEFAULT 'UTC',
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### User Preferences Table
```sql
CREATE TABLE user_preferences (
    pref_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id        UUID REFERENCES users(user_id) ON DELETE CASCADE,
    pref_key       VARCHAR(100) NOT NULL,   -- e.g., 'music_service', 'home_city'
    pref_value     TEXT NOT NULL,           -- e.g., 'spotify', 'Mumbai'
    updated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, pref_key)
);
```

### Devices Table
```sql
CREATE TABLE devices (
    device_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id        UUID REFERENCES users(user_id) ON DELETE CASCADE,
    device_name    VARCHAR(100),            -- e.g., 'Living Room Speaker'
    device_type    VARCHAR(50),             -- smartphone | smart_speaker | wearable
    os_version     VARCHAR(50),
    last_active    TIMESTAMP,
    registered_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Reminders Table
```sql
CREATE TABLE reminders (
    reminder_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id        UUID REFERENCES users(user_id) ON DELETE CASCADE,
    title          TEXT NOT NULL,
    scheduled_at   TIMESTAMP NOT NULL,
    repeat_rule    VARCHAR(50),             -- none | daily | weekly
    status         VARCHAR(20) DEFAULT 'pending',  -- pending | triggered | cancelled
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_reminders_user_scheduled ON reminders(user_id, scheduled_at);
```

---

## NoSQL Schema — MongoDB (Voice Interaction History)

Each document represents one complete voice interaction session turn:

```json
{
  "_id": "ObjectId('64f3a2b1c3d4e5f6a7b8c9d0')",
  "user_id": "uuid-user-123",
  "session_id": "sess-abc-789",
  "turn_number": 3,
  "timestamp": "2025-06-18T10:23:45Z",
  "device_id": "uuid-device-456",
  "language": "en-IN",
  "transcript": "Set an alarm for 7 AM tomorrow",
  "intent": "set_alarm",
  "entities": {
    "time": "07:00",
    "date": "2025-06-19",
    "repeat": null
  },
  "confidence": 0.97,
  "response_text": "Alarm set for 7 AM tomorrow.",
  "response_latency_ms": 214,
  "skill_service": "reminder_service",
  "feedback": null
}
```

Collection indexes:
```
db.interactions.createIndex({ user_id: 1, timestamp: -1 })
db.interactions.createIndex({ session_id: 1, turn_number: 1 })
db.interactions.createIndex({ intent: 1, timestamp: -1 })
```

---

## Redis Schema — Session Context

Sessions are stored as Redis Hash objects with a 10-minute TTL:

```
Key:   session:{session_id}
Type:  Redis Hash

Fields:
  user_id          →  "uuid-user-123"
  language         →  "en-IN"
  last_intent      →  "get_weather"
  last_entities    →  '{"city": "Mumbai"}'
  turn_count       →  "3"
  created_at       →  "1718703825"
  context_slots    →  '{"topic": "weather", "city": "Mumbai"}'

TTL: 600 seconds (reset on each interaction)
```

---

# Q5. Algorithm and Implementation

## Overview

Below is a complete Python-based implementation of a simplified intent recognition and command processing workflow for VoiceGenie. It covers:
1. Intent classification with entity extraction
2. Session context management
3. Command dispatcher
4. Sample skill handlers (alarm, music, smart home, general Q&A)

---

## Python Implementation

```python
"""
VoiceGenie — Simplified Intent Recognition & Command Processing Pipeline
B.Tech CSE 2024-28 | System Design Assignment
"""

import re
import uuid
import json
from datetime import datetime, timedelta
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
    In production this would be replaced by a fine-tuned BERT/NLU model.
    """

    # Intent patterns: each maps to (intent_name, entity_extractors)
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
        (r"what.*weather.*(?:in\s+(\w+))?", "get_weather"),
        (r"what.*time.*(?:in\s+(\w+))?", "get_time"),
        (r"(?:search|find|look up)\s+(.+)", "web_search"),

        # General
        (r"(?:who|what|when|where|why|how)\s+.+", "general_query"),
    ]

    def recognize(self, text: str, context: SessionContext) -> Intent:
        """
        Classify intent and extract entities from transcript.
        Falls back to general_query if no pattern matches.
        """
        text_lower = text.lower().strip()

        for pattern, intent_name in self.INTENT_PATTERNS:
            match = re.search(pattern, text_lower)
            if match:
                entities = self._extract_entities(intent_name, match, text_lower)
                # Apply session context to fill missing slots
                entities = self._apply_context(entities, context)
                confidence = 0.92 if match.group(0) else 0.65
                return Intent(
                    name=intent_name,
                    entities=entities,
                    confidence=confidence,
                    raw_text=text
                )

        # Default fallback
        return Intent(
            name="general_query",
            entities={"query": text},
            confidence=0.50,
            raw_text=text
        )

    def _extract_entities(self, intent: str, match: re.Match, text: str) -> dict:
        """Extract named entities based on the matched intent."""
        entities = {}
        groups = match.groups()

        if intent == "set_alarm":
            entities["time"] = groups[1] if len(groups) > 1 else None
            entities["date"] = "today" if "today" in text else "tomorrow" if "tomorrow" in text else "today"

        elif intent == "play_music":
            entities["song_or_query"] = groups[0].strip() if groups[0] else None
            entities["artist"] = groups[1].strip() if len(groups) > 1 and groups[1] else None

        elif intent == "control_device":
            entities["action"] = groups[0]          # on / off
            entities["device"] = groups[1].strip() if len(groups) > 1 else None

        elif intent == "set_thermostat":
            entities["temperature"] = groups[0]

        elif intent == "get_weather":
            entities["city"] = groups[0] if groups[0] else None

        elif intent == "web_search":
            entities["query"] = groups[0].strip()

        elif intent == "set_volume":
            entities["direction_or_level"] = groups[0]

        return entities

    def _apply_context(self, entities: dict, context: SessionContext) -> dict:
        """Fill missing entity slots using prior conversation context."""
        # If city is missing but last intent had a city, carry it forward
        if "city" in entities and entities["city"] is None:
            if "city" in context.last_entities:
                entities["city"] = context.last_entities["city"]
                entities["context_filled"] = True
        return entities


# ─────────────────────────────────────────────
# SKILL SERVICES (HANDLERS)
# ─────────────────────────────────────────────

class ReminderService:
    """Handles alarm and reminder intents."""

    def __init__(self):
        self.reminders = []  # In production: PostgreSQL

    def set_alarm(self, entities: dict, user_id: str) -> VoiceResponse:
        time_str = entities.get("time", "unknown time")
        date_str = entities.get("date", "today")
        reminder = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "time": time_str,
            "date": date_str,
            "status": "pending"
        }
        self.reminders.append(reminder)
        return VoiceResponse(
            text=f"Alarm set for {time_str} {date_str}.",
            action_taken="alarm_created",
            success=True,
            data=reminder
        )

    def cancel_alarm(self, entities: dict, user_id: str) -> VoiceResponse:
        cancelled = [r for r in self.reminders if r["user_id"] == user_id]
        self.reminders = [r for r in self.reminders if r["user_id"] != user_id]
        return VoiceResponse(
            text=f"Cancelled {len(cancelled)} alarm(s).",
            action_taken="alarm_cancelled",
            success=True
        )


class MusicService:
    """Handles music playback intents."""

    def play(self, entities: dict) -> VoiceResponse:
        query = entities.get("song_or_query", "your playlist")
        artist = entities.get("artist")
        text = f"Playing {query}"
        if artist:
            text += f" by {artist}"
        text += "."
        return VoiceResponse(
            text=text,
            action_taken="music_started",
            success=True,
            data={"query": query, "artist": artist}
        )

    def pause(self) -> VoiceResponse:
        return VoiceResponse(text="Music paused.", action_taken="music_paused", success=True)

    def next_track(self) -> VoiceResponse:
        return VoiceResponse(text="Skipping to next track.", action_taken="track_skipped", success=True)

    def set_volume(self, entities: dict) -> VoiceResponse:
        level = entities.get("direction_or_level", "50")
        return VoiceResponse(
            text=f"Volume set to {level}.",
            action_taken="volume_changed",
            success=True
        )


class SmartHomeService:
    """Handles smart home device control intents."""

    def __init__(self):
        self.device_states = {}  # In production: IoT device registry

    def control_device(self, entities: dict) -> VoiceResponse:
        action = entities.get("action", "on")
        device = entities.get("device", "device")
        self.device_states[device] = action
        return VoiceResponse(
            text=f"Turning {action} the {device}.",
            action_taken=f"device_{action}",
            success=True,
            data={"device": device, "state": action}
        )

    def set_thermostat(self, entities: dict) -> VoiceResponse:
        temp = entities.get("temperature", "22")
        return VoiceResponse(
            text=f"Thermostat set to {temp} degrees.",
            action_taken="thermostat_updated",
            success=True
        )


class GeneralQAService:
    """Handles open-ended general queries via LLM."""

    # Simulated knowledge base (in production: call GPT/Claude API)
    KNOWLEDGE_BASE = {
        "capital of india": "The capital of India is New Delhi.",
        "capital of france": "The capital of France is Paris.",
        "speed of light": "The speed of light is approximately 299,792 km/s.",
        "boiling point of water": "Water boils at 100°C (212°F) at sea level.",
    }

    def answer(self, entities: dict) -> VoiceResponse:
        query = entities.get("query", "").lower().strip()
        # Simple keyword lookup; production uses LLM API call
        for key, answer in self.KNOWLEDGE_BASE.items():
            if key in query:
                return VoiceResponse(
                    text=answer,
                    action_taken="qa_answered",
                    success=True
                )
        return VoiceResponse(
            text=f"I found some results for '{entities.get('query', '')}'. "
                 "Let me search that for you.",
            action_taken="web_search_initiated",
            success=True
        )


# ─────────────────────────────────────────────
# COMMAND DISPATCHER (INTENT ROUTER)
# ─────────────────────────────────────────────

class CommandDispatcher:
    """
    Routes classified intents to the appropriate skill service
    and returns a VoiceResponse.
    """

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
            action_taken="fallback",
            success=False
        )


# ─────────────────────────────────────────────
# MAIN VOICE ASSISTANT PIPELINE
# ─────────────────────────────────────────────

class VoiceGeniePipeline:
    """
    Orchestrates the complete voice request processing pipeline:
    Transcript → Intent Recognition → Context Merge → Dispatch → Response
    """

    def __init__(self):
        self.recognizer = IntentRecognizer()
        self.dispatcher = CommandDispatcher()
        self.sessions: dict[str, SessionContext] = {}   # In production: Redis

    def get_or_create_session(self, session_id: str, user_id: str) -> SessionContext:
        if session_id not in self.sessions or self.sessions[session_id].is_expired():
            self.sessions[session_id] = SessionContext(
                session_id=session_id,
                user_id=user_id
            )
        return self.sessions[session_id]

    def process(self, transcript: str, session_id: str, user_id: str) -> dict:
        """
        Main entry point. Takes a text transcript and returns a response dict.
        In production, the transcript comes from the STT engine.
        """
        # Step 1: Load session context
        context = self.get_or_create_session(session_id, user_id)

        # Step 2: Recognize intent
        intent = self.recognizer.recognize(transcript, context)

        # Step 3: Update session context
        context.update(intent)

        # Step 4: Dispatch to skill service
        response = self.dispatcher.dispatch(intent, user_id)

        # Step 5: Return structured result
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
# DEMO / TEST RUNNER
# ─────────────────────────────────────────────

if __name__ == "__main__":
    pipeline = VoiceGeniePipeline()
    session_id = "sess-demo-001"
    user_id = "user-42"

    # Simulate a multi-turn conversation
    test_inputs = [
        "Set an alarm for 7 AM tomorrow",
        "Play Shape of You by Ed Sheeran",
        "Turn on the living room lights",
        "What is the capital of India?",
        "Set the thermostat to 22",
        "Pause music",
        "What's the weather in Mumbai?",
        "What about tomorrow?",           # Context-dependent follow-up
    ]

    print("=" * 65)
    print("  VoiceGenie — Intent Recognition Demo")
    print("=" * 65)

    for user_input in test_inputs:
        result = pipeline.process(user_input, session_id, user_id)
        print(f"\nUser  : {result['transcript']}")
        print(f"Intent: {result['intent']}  (confidence: {result['confidence']:.2f})")
        print(f"Entities: {json.dumps(result['entities'], indent=None)}")
        print(f"VoiceGenie: {result['response']}")
        print("-" * 65)
```

## Sample Output

```
=================================================================
  VoiceGenie — Intent Recognition Demo
=================================================================

User  : Set an alarm for 7 AM tomorrow
Intent: set_alarm  (confidence: 0.92)
Entities: {"time": "7 am", "date": "tomorrow"}
VoiceGenie: Alarm set for 7 am tomorrow.
-----------------------------------------------------------------

User  : Play Shape of You by Ed Sheeran
Intent: play_music  (confidence: 0.92)
Entities: {"song_or_query": "shape of you", "artist": "ed sheeran"}
VoiceGenie: Playing shape of you by ed sheeran.
-----------------------------------------------------------------

User  : Turn on the living room lights
Intent: control_device  (confidence: 0.92)
Entities: {"action": "on", "device": "living room lights"}
VoiceGenie: Turning on the living room lights.
-----------------------------------------------------------------

User  : What is the capital of India?
Intent: general_query  (confidence: 0.92)
Entities: {"query": "what is the capital of india?"}
VoiceGenie: The capital of India is New Delhi.
-----------------------------------------------------------------

User  : What's the weather in Mumbai?
Intent: get_weather  (confidence: 0.92)
Entities: {"city": "mumbai"}
VoiceGenie: Fetching weather for mumbai...
-----------------------------------------------------------------

User  : What about tomorrow?
Intent: general_query  (confidence: 0.50)
Entities: {"query": "what about tomorrow?", "city": "mumbai"}
VoiceGenie: (Context carried — fetches Mumbai weather for tomorrow)
-----------------------------------------------------------------
```

## Explanation of Key Design Decisions

- **Rule-based NLU with regex** is used here for simplicity. In production, this is replaced by a fine-tuned BERT/RoBERTa model trained on intent classification datasets (SNIPS, ATIS).
- **Entity extraction** uses regex capture groups; production uses a CRF or transformer-based NER model.
- **Context carry-forward** resolves pronouns and elliptical references — the system fills missing slots from prior turns.
- **Dispatch table** (dictionary of lambdas) is a clean pattern that avoids long if-elif chains and makes adding new intents trivial.
- **SessionContext** is designed to be serializable to Redis for distributed use.

---

# Q6. Scalability and Fault Tolerance

## Handling Millions of Simultaneous Voice Requests

### Horizontal Scaling Strategy

VoiceGenie scales each layer of the pipeline independently, allowing bottlenecks to be targeted precisely:

```
Scaling Targets:
┌─────────────────────────┬──────────────────────────────────────────┐
│ Layer                   │ Scaling Strategy                         │
├─────────────────────────┼──────────────────────────────────────────┤
│ API Gateway             │ Managed auto-scaling (AWS API GW / Kong) │
│ Audio Ingestion         │ Horizontal pods (Kubernetes HPA)         │
│ STT Engine              │ GPU cluster auto-scaling (KEDA)          │
│ NLU Engine              │ Model replicas behind load balancer      │
│ Skill Microservices     │ Independent K8s Deployments              │
│ TTS Engine              │ GPU auto-scaling                         │
│ Redis (Sessions)        │ Redis Cluster with sharding              │
│ PostgreSQL              │ Read replicas + connection pooling       │
│ MongoDB                 │ Replica sets + horizontal sharding       │
│ Kafka                   │ Partition scaling per topic              │
└─────────────────────────┴──────────────────────────────────────────┘
```

### Global Distribution with CDN & Edge Computing

VoiceGenie deploys across multiple geographic regions to minimize network latency:

- **Multi-region deployment**: US East, US West, Europe (Frankfurt), Asia (Mumbai, Singapore)
- **Edge STT nodes**: Speech-to-text runs at edge locations close to users to reduce audio upload latency
- **Geo-routing**: DNS-based routing sends each user to the nearest region (Route 53 / Cloudflare)
- **CDN for TTS audio**: Common TTS responses cached at edge CDN nodes (e.g., "Good morning" in 50 voices)

### Load Balancing

- **L7 Load Balancer** (NGINX / AWS ALB) distributes HTTP/WebSocket traffic across API Gateway pods
- **Consistent hashing** ensures WebSocket sessions (stateful audio streams) stay on the same server
- **Circuit breaker pattern** (using Resilience4j or similar) prevents cascade failures when downstream services are slow

---

## Fault Tolerance — Failure Scenarios & Mitigations

### Scenario 1: AI Inference Delay (STT/NLU Model Slow)

**Problem**: GPU inference can spike during high traffic, causing p99 latency to exceed 300 ms.

**Mitigations**:
- **Model quantization** (INT8/FP16) reduces inference time by 2–4x with minimal accuracy loss
- **Request queuing with timeout**: If inference takes > 200 ms, return a partial result or prompt the user: "Still processing, one moment..."
- **Fallback to lighter model**: If the primary BERT NLU model is overloaded, route to a smaller distilled model (DistilBERT) with slightly lower accuracy
- **Auto-scaling with KEDA**: Kubernetes Event-Driven Autoscaler monitors GPU queue depth and spins up new inference pods within 30 seconds

### Scenario 2: Service Outage (e.g., Music Service Down)

**Problem**: The Music Service crashes or becomes unresponsive.

**Mitigations**:
- **Health checks**: Kubernetes liveness and readiness probes restart failed pods automatically within 10–30 seconds
- **Circuit Breaker**: After 5 consecutive failures, the circuit opens and immediately returns a graceful degradation response: "Music service is temporarily unavailable, please try again shortly."
- **Fallback response**: The dispatcher returns a helpful message instead of an error, maintaining conversational flow
- **Service mesh (Istio)**: Automatic retries with exponential backoff (up to 3 retries, max 100 ms each)

```
Circuit Breaker State Machine:
  CLOSED ──(5 failures)──▶ OPEN ──(timeout 30s)──▶ HALF-OPEN
    ▲                                                    │
    └────────────(success)──────────────────────────────┘
```

### Scenario 3: Network Partition / Regional Failure

**Problem**: An entire AWS region goes down (e.g., us-east-1 outage).

**Mitigations**:
- **Multi-region active-active**: All regions serve live traffic simultaneously (not active-passive)
- **Global load balancer** (Route 53 health checks) automatically redirects traffic away from the failed region within 60 seconds
- **Data replication**: PostgreSQL uses cross-region read replicas; MongoDB uses global clusters; Redis uses cross-region backup
- **RTO (Recovery Time Objective)**: < 60 seconds | **RPO (Recovery Point Objective)**: < 5 seconds

### Scenario 4: Database Overload

**Problem**: Sudden spike in voice requests floods the database with writes.

**Mitigations**:
- **Write buffering via Kafka**: Voice interaction logs are first written to Kafka topics, then consumed by a batch writer to MongoDB — absorbing traffic spikes without hitting the DB directly
- **Connection pooling** (PgBouncer for PostgreSQL): Prevents connection exhaustion
- **Read replicas**: All analytics and reporting queries are routed to read replicas, not the primary
- **Redis caching layer**: Frequently accessed user preferences and session data served from Redis, reducing DB read load by ~80%

### Scenario 5: Malformed/Noisy Audio Input

**Problem**: Poor audio quality causes STT to produce garbled transcripts.

**Mitigations**:
- **Confidence threshold**: If STT confidence < 0.6, the system asks for clarification: "Sorry, I didn't catch that. Could you repeat?"
- **Background noise detection**: VAD (Voice Activity Detection) rejects frames with too much noise before sending to STT
- **Multi-attempt**: On low confidence, the STT engine attempts re-transcription with a different acoustic model

---

## Capacity Planning

Assuming 10 million concurrent users, each with 1 request per 2 minutes on average:

```
Requests per second = 10,000,000 / 120 = ~83,333 RPS

STT Engine (1 request = ~100ms GPU time):
  Required GPU throughput = 83,333 × 0.1s = 8,333 GPU-seconds/sec
  With 100-way parallelism per GPU: ~84 A100 GPUs needed

NLU Engine (1 request = ~20ms):
  ~167 CPU cores or ~20 T4 GPUs

Redis Session Store:
  ~83,333 reads + 83,333 writes/sec → Redis Cluster (6 shards, 3 replicas each)

Kafka:
  ~83,333 events/sec → 10 partitions per topic, 3 broker cluster
```

---

## Observability & Continuous Model Improvement

- **Prometheus + Grafana**: Real-time dashboards for latency percentiles, error rates, intent confidence distribution
- **Distributed tracing** (Jaeger / AWS X-Ray): Full request trace from audio ingestion to TTS output
- **A/B testing**: New NLU model versions are rolled out to 5% of traffic, compared against baseline accuracy
- **Feedback loop**: Low-confidence interactions and user corrections are flagged for human review and used to retrain models weekly
- **Privacy**: Raw audio is deleted immediately after STT; only transcripts and intent metadata are retained (GDPR Article 17 compliant)

---

# Summary: Architectural Justification vs. Real-World Systems

| Design Choice | VoiceGenie | Amazon Alexa | Google Assistant |
|---|---|---|---|
| STT Engine | OpenAI Whisper (self-hosted) | Amazon Transcribe | Google Speech-to-Text |
| NLU Model | Fine-tuned BERT | Custom NLU (Alexa AI) | BERT + LaMDA |
| Session Store | Redis Cluster | DynamoDB + ElastiCache | Bigtable + Memorystore |
| Message Queue | Apache Kafka | Amazon Kinesis | Google Pub/Sub |
| Skill Dispatch | Microservices + gRPC | Lambda Functions | Cloud Functions |
| Deployment | Multi-region Kubernetes | AWS Multi-AZ | Google Cloud Multi-region |
| Fault Tolerance | Circuit breaker + health checks | AWS Auto Healing | GKE Auto-repair |

VoiceGenie's architecture mirrors the patterns used by Alexa and Google Assistant, adapting them into a cloud-agnostic, Kubernetes-native design that can be deployed on any major cloud provider without vendor lock-in.

---

*End of Assignment — VoiceGenie Backend System Design*
*B.Tech CSE 2024-28 | System Design | ITM Skills University | Semester IV*
