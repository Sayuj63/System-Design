# VoiceGenie — Complete VIVA Preparation Guide
## ITM Skills University | B.Tech CSE 2024-28 | System Design | Semester IV

> This document covers every possible viva question across your VoiceGenie project,
> general system design theory, scalability, databases, networking, security, and Python.
> Every answer includes a VoiceGenie-specific example where applicable.

---

## TABLE OF CONTENTS

1. [Your VoiceGenie Project — Direct Questions](#1-your-voicegenie-project--direct-questions)
2. [Requirements Analysis](#2-requirements-analysis)
3. [System Architecture](#3-system-architecture)
4. [Voice Processing & Workflow](#4-voice-processing--workflow)
5. [Database Design](#5-database-design)
6. [Python Implementation](#6-python-implementation)
7. [Scalability & Fault Tolerance](#7-scalability--fault-tolerance)
8. [Networking & Protocols](#8-networking--protocols)
9. [Caching — Deep Dive](#9-caching--deep-dive)
10. [Databases — Deep Dive](#10-databases--deep-dive)
11. [Distributed Systems Concepts](#11-distributed-systems-concepts)
12. [Message Queues & Event Streaming](#12-message-queues--event-streaming)
13. [Load Balancing](#13-load-balancing)
14. [Security & Authentication](#14-security--authentication)
15. [Microservices & Architecture Patterns](#15-microservices--architecture-patterns)
16. [CAP Theorem & Consistency](#16-cap-theorem--consistency)
17. [Monitoring, Logging & Reliability](#17-monitoring-logging--reliability)
18. [REST APIs & HTTP](#18-rest-apis--http)
19. [Python — System Design Concepts](#19-python--system-design-concepts)
20. [Quick-Fire Answers](#20-quick-fire-answers)

---

---

## 1. Your VoiceGenie Project — Direct Questions

**Q: Explain your project in one minute.**
> VoiceGenie is a scalable backend system for a voice assistant — similar to Alexa or Google Assistant. When a user speaks, the device streams audio to our API Gateway over WebSocket. The Audio Ingestion Service cleans the audio and sends it to an STT engine which converts speech to text. The NLU engine classifies the intent — like "set_alarm" or "play_music" — and extracts entities like time and song name. The Intent Router dispatches the request to the correct skill microservice. The response is converted back to speech by the TTS engine and streamed back to the device. The whole pipeline completes in under 300ms.

**Q: Why did you choose microservices over a monolith?**
> Each skill (music, reminders, smart home) scales independently. During morning hours, the alarm service gets heavy traffic. We shouldn't scale the entire system — only that service. Also, a bug in the Music Service won't crash the Reminder Service.

**Q: Your Python code doesn't actually capture audio — is the assignment incomplete?**
> No. The assignment asks for "Python-based implementation logic for intent recognition and command processing workflow." The STT engine is described as an architecture component — implementing OpenAI Whisper or a microphone listener is out of scope. My code correctly implements the post-STT pipeline: NLU, session context, dispatch, and skill handlers.

**Q: What happens if the NLU model is wrong about an intent?**
> The confidence score handles this. If confidence < 0.6, VoiceGenie asks for clarification — "Did you mean X or Y?" For VoiceGenie, a false positive on "control_device" turning something off unexpectedly is worse than asking once more.

**Q: How does VoiceGenie handle multi-turn conversation?**
> The SessionContext class stores the last intent and entities in Redis with a 10-minute TTL. If a user asks "What's the weather in Mumbai?" and follows up with "What about tomorrow?", the system carries "city: Mumbai" forward from the session context and fills the missing slot automatically.

**Q: What database would you use for storing voice interaction history and why not SQL?**
> MongoDB. Voice interaction records have a flexible, nested schema — entities vary per intent (an alarm has time/date, music has song/artist). SQL would require either many nullable columns or complex joins. MongoDB stores each interaction as a self-contained document, handles high write volume, and scales horizontally with sharding.

**Q: How would VoiceGenie handle 10 million concurrent users?**
> Horizontally scale each layer independently using Kubernetes. STT engine scales with GPU pods via KEDA. API Gateway is managed auto-scaling. Sessions are distributed across a Redis Cluster with 6 shards. Deploy across 4 geographic regions with Route 53 geo-routing so users connect to the nearest region.

**Q: How do you ensure privacy in VoiceGenie?**
> Raw audio is deleted immediately after STT — never stored. Only the text transcript and intent metadata are retained. Analytics are anonymized. GDPR Article 17 (right to erasure) is supported — a user can request deletion of all interaction history. No passwords or PII are logged.

**Q: What is the role of Kafka in your architecture?**
> Kafka decouples the voice pipeline from slow operations. When a smart home command is dispatched, it's published to a Kafka topic and acknowledged instantly. The Smart Home Service consumes it asynchronously. VoiceGenie responds "Turning on the lights" without waiting for the IoT device to confirm. Also used for analytics events and audit logging.

**Q: How does the circuit breaker work in VoiceGenie?**
> If the Music Service returns 5 consecutive errors, the circuit "opens" — all requests immediately return "Music service temporarily unavailable" without even trying to call the service. After 30 seconds, the circuit moves to half-open and tries one request. If it succeeds, the circuit closes. This prevents one failing service from hanging the entire pipeline.

---

## 2. Requirements Analysis

**Q: What are functional requirements?**
> What the system does — the features. For VoiceGenie: convert speech to text, classify intent, control smart home devices, play music, set reminders, answer queries, support multi-turn conversation.

**Q: What are non-functional requirements?**
> How the system behaves. For VoiceGenie: latency < 300ms (p99), 99.99% availability, 10M+ concurrent users, 50+ language support, GDPR compliance, end-to-end TLS encryption.

**Q: Why is low latency the most critical NFR for a voice assistant?**
> Human conversation has natural pauses of ~200–300ms. If the assistant responds slower than ~500ms, the interaction feels broken and unnatural. Unlike a web page where 2 seconds is acceptable, voice is a real-time medium. Streaming STT (returning partial transcripts while the user speaks) and parallel pipeline execution are used to stay under 300ms.

**Q: Why is multilingual support important?**
> VoiceGenie targets a global market. India alone has 22 official languages. A voice assistant that only understands English excludes the majority of users. Multilingual support requires not just translation but dialect awareness, regional idioms, and locale-specific service integrations (local music, regional news).

**Q: What is the difference between availability and reliability?**
> Availability = the system is up and accessible (measured as uptime %). Reliability = the system performs correctly when it's up (no wrong answers, no data corruption). A system can be highly available but unreliable (always up but gives wrong answers). VoiceGenie targets both: 99.99% uptime and confidence-scored intent classification.

**Q: What is an SLA?**
> Service Level Agreement — a contract between a service provider and customer defining guaranteed performance levels with consequences for violation. Example: "99.9% uptime or 10% credit on next bill." VoiceGenie's SLA to enterprise customers would be 99.99% uptime and p99 latency < 500ms.

---

---

## 3. System Architecture

**Q: What is Client-Server Architecture?**
> A model where clients (devices) request services and servers provide them. The client handles presentation and user interaction; the server handles business logic and data. VoiceGenie: smart speaker = client, backend pipeline = server. The client only does wake-word detection locally — all intelligence is server-side.

**Q: What is a monolithic architecture?**
> All components of the application are in one codebase and deployed as one unit. Simple to develop initially but hard to scale, test, and deploy independently. A bug in one module can crash everything.

**Q: What is microservices architecture?**
> Application is broken into small, independent services, each owning its own data and deployed separately. VoiceGenie has separate services: STT, NLU, Music, Reminders, Smart Home, TTS. Each scales independently, can be written in different languages, and fails in isolation.

**Q: When would you choose monolith over microservices?**
> Early stage startup or small team. Microservices add operational complexity — you need service discovery, distributed tracing, API gateways, container orchestration. If your team is 3 people, a monolith ships faster. Migrate to microservices when you feel the pain of the monolith (deploy conflicts, scaling bottlenecks, team coordination issues).

**Q: What is an API Gateway?**
> A single entry point for all client requests. Handles: authentication, rate limiting, SSL termination, request routing, load balancing, and logging. Clients never talk directly to internal services. VoiceGenie uses Kong or AWS API Gateway to route WebSocket audio streams and REST requests.

**Q: What is a service mesh?**
> Infrastructure layer for service-to-service communication. Handles retries, timeouts, circuit breaking, load balancing, and mutual TLS between services — without changing application code. Istio with Envoy sidecars is the most common. VoiceGenie uses it for automatic retries between NLU and skill services.

**Q: What is the difference between synchronous and asynchronous communication?**
> Synchronous: caller waits for a response (REST, gRPC). Simple but the caller is blocked. Asynchronous: caller sends a message and continues — response comes later via callback or queue (Kafka, RabbitMQ). VoiceGenie uses sync for the voice pipeline (need immediate response) and async for smart home commands and analytics.

**Q: What is an event-driven architecture?**
> Services communicate by publishing and consuming events rather than direct calls. Producer doesn't know who consumes the event. Loose coupling, high scalability. VoiceGenie: Intent Router publishes a "intent_classified" event to Kafka. Multiple consumers (skill services, analytics, logging) react independently.

---

## 4. Voice Processing & Workflow

**Q: What is STT (Speech-to-Text)?**
> Converts audio waveforms to text transcripts. Uses acoustic models trained on millions of hours of speech. VoiceGenie uses OpenAI Whisper or Mozilla DeepSpeech. Streaming STT returns partial transcripts as the user speaks, enabling early processing.

**Q: What is VAD (Voice Activity Detection)?**
> Detects when a user is actually speaking vs. silence or background noise. Prevents wasting STT compute on empty audio. Also detects end-of-utterance to know when the user has finished speaking.

**Q: What is NLU (Natural Language Understanding)?**
> Extracts meaning from text. Two main tasks: (1) Intent Classification — what does the user want? (2) Named Entity Recognition (NER) — what are the key data points? For "Set an alarm for 7 AM tomorrow": intent = set_alarm, entities = {time: "07:00", date: "tomorrow"}.

**Q: What is TTS (Text-to-Speech)?**
> Converts text to natural-sounding audio. Neural TTS models (WaveNet, VITS) produce human-like speech. VoiceGenie supports per-user voice profiles — a user can choose a voice, accent, and speaking rate.

**Q: What is Wake Word Detection?**
> A lightweight on-device model that continuously listens for a trigger phrase ("Hey VoiceGenie") without sending audio to the server. Only after the wake word is detected does the device open a WebSocket and start streaming audio. Protects privacy and reduces server load.

**Q: Why use WebSockets for audio streaming instead of HTTP?**
> Audio is a continuous bidirectional stream. HTTP is request-response — you'd need a new request per audio chunk, adding ~100ms overhead per packet. WebSocket maintains one persistent connection with low-latency full-duplex communication. Essential for streaming audio and streaming TTS response back simultaneously.

**Q: What is intent classification?**
> A machine learning classification task that maps a text input to a predefined intent category. "Play Blinding Lights" → play_music. Trained on labelled datasets (SNIPS, ATIS). VoiceGenie's production system uses a fine-tuned BERT model; the Python demo uses regex patterns.

**Q: What is entity extraction / NER?**
> Identifying and labelling key data spans in text. In "Remind me at 6 PM on Friday": time=18:00, date=Friday. Uses sequence labelling models (CRF, BERT-NER). Critical for slot-filling in voice commands.

**Q: What is slot filling?**
> Collecting all required parameters for an intent before executing it. If a user says "Set an alarm" without specifying a time, VoiceGenie asks "At what time?" — filling the missing slot through dialogue rather than failing.

---

## 5. Database Design

**Q: Why use polyglot persistence?**
> Different data types have different access patterns. One database can't optimally serve all of them. VoiceGenie uses: PostgreSQL for structured user profiles (ACID transactions), MongoDB for flexible interaction history (high write volume, schema variability), Redis for session state (sub-millisecond latency, TTL-based expiry).

**Q: Why is Redis used for sessions instead of a database?**
> Sessions need sub-millisecond read/write — Redis is in-memory. Sessions expire naturally — Redis has built-in TTL. Sessions need atomic updates — Redis commands are atomic. A database would add 10–50ms per request just for session lookup.

**Q: What is a TTL (Time-to-Live)?**
> An expiry time set on a cache or session entry. After TTL expires, the data is automatically deleted. VoiceGenie sessions have a 10-minute idle TTL — if a user hasn't spoken for 10 minutes, the conversation context is cleared.

**Q: Why use MongoDB for voice interaction history?**
> Each interaction has a different entity structure depending on intent. SQL would require many nullable columns or a complex EAV (Entity-Attribute-Value) schema. MongoDB stores each interaction as a flexible JSON document. Also handles high write throughput with replica sets and horizontal sharding.

**Q: What is an index in a database and why is it needed?**
> A data structure (B-tree or hash) that allows the database to find rows without a full table scan. Like a book index. Without an index on `user_id`, querying a user's history means scanning millions of rows. With an index, it's a direct lookup. Trades write speed and disk space for read speed.

**Q: What is database normalization?**
> Organizing data to reduce redundancy. Store each piece of data once and reference it with foreign keys. Ensures consistency — update one place, reflected everywhere. VoiceGenie's user name is stored once in the users table, not repeated in every interaction record.

**Q: What is denormalization and when do you use it?**
> Intentionally duplicating data to avoid joins and improve read speed. Used when read performance is critical and data rarely changes. Social media feeds are denormalized — author name and avatar are stored with every post to avoid joining users table on every feed load.

---

---

## 6. Python Implementation

**Q: What is a dataclass in Python?**
> A decorator that auto-generates `__init__`, `__repr__`, and `__eq__` for classes that mainly hold data. Cleaner than writing boilerplate. VoiceGenie uses `@dataclass` for `Intent`, `SessionContext`, and `VoiceResponse`.

**Q: What is a lambda function in Python?**
> An anonymous single-expression function. `lambda x: x * 2`. Used in VoiceGenie's dispatch table: `"play_music": lambda: self.music_service.play(ent)` — a clean way to map intent names to handler calls without long if-elif chains.

**Q: Why use a dispatch table (dictionary of lambdas) instead of if-elif?**
> O(1) lookup vs O(n) chain of if-elif checks. Adding a new intent means adding one dictionary entry — no touching existing code. Follows the Open/Closed Principle — open for extension, closed for modification.

**Q: What is a dataclass field with default_factory?**
> `field(default_factory=dict)` creates a new dict instance for each object. Without it, all instances share the same mutable default — a common Python bug. Used in SessionContext for `last_entities`.

**Q: What is a Generator in Python?**
> A function that yields values one at a time using `yield` instead of returning all values at once. Memory efficient — doesn't load the entire result into memory. In VoiceGenie, streaming STT responses could be a generator — yielding partial transcript chunks as they arrive instead of waiting for the full transcript.

```python
def stream_transcript(audio_chunks):
    for chunk in audio_chunks:
        partial = stt_engine.process_chunk(chunk)
        yield partial  # caller gets each partial transcript immediately
```

**Q: What is a Python decorator?**
> A function that wraps another function to add behavior without modifying it. Common uses: logging, authentication, caching, retry logic.

```python
def require_auth(func):
    def wrapper(request, *args, **kwargs):
        if not request.headers.get("Authorization"):
            return {"error": "Unauthorized"}, 401
        return func(request, *args, **kwargs)
    return wrapper

@require_auth
def get_user_profile(request):
    ...
```

**Q: What is the difference between `__str__` and `__repr__`?**
> `__str__` is human-readable output. `__repr__` is unambiguous developer-facing representation, ideally showing how to reconstruct the object. `@dataclass` auto-generates `__repr__`.

**Q: What are type hints in Python?**
> Annotations declaring expected types: `def process(text: str, session_id: str) -> dict`. Not enforced at runtime but caught by static analysers (mypy) and improves readability. Used throughout VoiceGenie's pipeline.

**Q: What is the difference between a list and a dictionary lookup in Python performance?**
> List search is O(n) — checks every element. Dictionary lookup is O(1) — hash-based direct access. VoiceGenie's dispatch table uses a dict so finding the right handler for an intent is O(1) regardless of how many intents exist.

**Q: What is exception handling in Python?**
> `try/except` blocks catch and handle errors gracefully. In VoiceGenie's dispatcher, if a skill service raises an exception, we catch it and return a graceful degradation response instead of crashing the pipeline.

```python
try:
    response = self.music_service.play(entities)
except ServiceUnavailableError:
    response = VoiceResponse("Music service is unavailable.", "fallback", False)
```

---

## 7. Scalability & Fault Tolerance

**Q: What is the difference between vertical and horizontal scaling?**
> Vertical (scale up): add more CPU/RAM to the same machine. Has a hard limit (biggest machine available) and a single point of failure. Horizontal (scale out): add more machines. No theoretical limit, fault tolerant. VoiceGenie scales horizontally — adds more STT pods, not bigger STT machines.

**Q: What is auto-scaling?**
> Automatically adding or removing instances based on load metrics. VoiceGenie uses KEDA (Kubernetes Event-Driven Autoscaling) — when the STT job queue depth exceeds a threshold, new GPU pods are spun up within 30 seconds. When load drops, pods scale down to save cost.

**Q: What is a load balancer?**
> Distributes incoming requests across multiple server instances. Ensures no single instance is overwhelmed. VoiceGenie's L7 load balancer also handles SSL termination, health checks, and sticky sessions for WebSocket connections.

**Q: What load balancing algorithms exist?**
> - **Round Robin**: requests go to each server in turn. Simple, equal distribution.
> - **Weighted Round Robin**: servers with more capacity get more requests.
> - **Least Connections**: send to the server with fewest active connections. Best for long-lived WebSocket connections.
> - **IP Hash / Consistent Hashing**: same client always goes to same server. Used for session stickiness in VoiceGenie.
> - **Random**: randomly pick a server. Surprisingly effective at scale.

**Q: What is a single point of failure (SPOF)?**
> A component whose failure causes the entire system to fail. VoiceGenie eliminates SPOFs by: running multiple API Gateway instances, Redis Cluster (not single Redis), multi-region deployment, and load balancer redundancy (active-active LB pair).

**Q: What is graceful degradation?**
> When a component fails, the system continues functioning with reduced capability rather than crashing entirely. VoiceGenie: if the Music Service is down, the voice assistant still handles alarms, smart home commands, and Q&A — only music is unavailable. User gets a clear message instead of an error.

**Q: What is a circuit breaker?**
> Monitors calls to a service. After N consecutive failures, "opens" the circuit — subsequent calls immediately return an error without attempting the call. After a timeout, moves to "half-open" and tries one request. If successful, circuit closes. Prevents cascading failures. Used in VoiceGenie for all downstream skill service calls.

**Q: What is back pressure?**
> When a downstream service is slower than upstream input rate, the queue grows unboundedly. Back pressure signals upstream to slow down. In VoiceGenie, if skill services can't keep up with intent dispatches, Kafka applies back pressure — new audio requests are queued or rejected with a "busy" response.

**Q: What is the thundering herd problem?**
> When a popular cache key expires, thousands of simultaneous requests all miss the cache and hit the database at once. Solutions: (1) Mutex/lock — only one request rebuilds the cache, others wait. (2) Probabilistic early expiration — refresh before the key actually expires. (3) Background refresh — a separate process proactively refreshes hot keys.

**Q: What is geo-distribution and why does VoiceGenie need it?**
> Deploying in multiple geographic regions (US, Europe, Asia). A user in Mumbai talking to a server in Virginia adds 200ms of network latency alone — already exceeding the entire pipeline budget. VoiceGenie deploys in Mumbai/Singapore for Asian users, Frankfurt for European users. Route 53 geo-routing sends each user to the nearest region.

**Q: What is RTO and RPO?**
> **RTO** (Recovery Time Objective): maximum acceptable downtime after a failure. VoiceGenie: < 60 seconds.
> **RPO** (Recovery Point Objective): maximum acceptable data loss. VoiceGenie: < 5 seconds (how much interaction history could be lost in a crash).

---

## 8. Networking & Protocols

**Q: What happens when you type a URL in a browser?**
> 1. Browser checks local DNS cache
> 2. DNS resolver queries root → TLD → authoritative DNS servers to resolve the domain to an IP
> 3. TCP 3-way handshake (SYN → SYN-ACK → ACK)
> 4. TLS handshake (for HTTPS) — exchange certificates, agree on cipher
> 5. HTTP request sent
> 6. Server processes and responds
> 7. Browser renders HTML, fetches CSS/JS/images

**Q: What is DNS?**
> Domain Name System — translates human-readable domain names (voicegenie.com) to IP addresses (52.14.23.100). A distributed hierarchical database. Without DNS, users would need to remember IP addresses. DNS is cached at multiple levels (browser, OS, resolver) to reduce lookup time.

**Q: What is the difference between TCP and UDP?**
> TCP: connection-oriented, guaranteed delivery, ordered, error-checked. Slower. Used for: HTTP, WebSocket, database connections, file transfers.
> UDP: connectionless, no delivery guarantee, no ordering. Faster. Used for: DNS, video streaming, VoIP, online gaming. VoiceGenie uses TCP (WebSocket) for audio because losing audio chunks would corrupt the transcript.

**Q: What is HTTP/2 and why is it better?**
> Supports multiplexing — multiple requests over one TCP connection simultaneously. HTTP/1.1 sends one at a time. Also supports header compression (HPACK) and server push. VoiceGenie's API Gateway uses HTTP/2 for all internal service communication.

**Q: What is gRPC?**
> Remote Procedure Call framework using Protocol Buffers (binary serialization) over HTTP/2. Faster than REST+JSON, strongly typed, auto-generates client/server code. VoiceGenie uses gRPC internally (STT → NLU, NLU → Dispatcher) for low-latency service calls. REST is used for public-facing APIs.

**Q: What is WebSocket?**
> Full-duplex persistent connection over TCP. Unlike HTTP, no request-response cycle — either side can send data at any time. VoiceGenie uses WebSocket for: (1) streaming audio from device to server, (2) streaming TTS audio response back to device.

**Q: What is a CDN?**
> Content Delivery Network — globally distributed edge servers that cache content close to users. VoiceGenie uses CDN for: pre-cached TTS audio responses ("Good morning", "Alarm set"), static SDK assets, and edge STT nodes to reduce audio upload latency.

**Q: What is SSL/TLS?**
> Cryptographic protocol that provides encrypted, authenticated communication. TLS 1.3 is current. Client and server exchange certificates, verify identity, agree on encryption keys (key exchange), then communicate encrypted. VoiceGenie enforces TLS 1.3 for all client connections — audio contains private voice data.

**Q: What is a reverse proxy?**
> A server that sits in front of backend servers, receiving client requests and forwarding them. Hides internal architecture, handles SSL termination, load balancing, caching, and compression. NGINX and Envoy are common. VoiceGenie's API Gateway acts as a reverse proxy.

---

---

## 9. Caching — Deep Dive

**Q: What is caching?**
> Storing frequently accessed data in a fast layer (memory) to avoid re-computing or re-fetching it. VoiceGenie caches: weather responses (5-min TTL), user preferences (1-hour TTL), common TTS audio at the CDN edge.

**Q: What data should NOT be cached?**
> Highly personalised real-time data (current bank balance), sensitive security data (auth tokens mid-flow), frequently changing data where staleness is unacceptable (live stock prices), and large binary blobs (unless at CDN).

**Q: What is the cache-aside pattern?**
> 1. Application checks cache first
> 2. Cache hit → return cached data
> 3. Cache miss → fetch from database, store in cache, return to client
> Application code controls the cache. VoiceGenie uses cache-aside for user preferences.

**Q: What is write-through caching?**
> On every write, update both cache and database simultaneously. Strong consistency. Slower writes. Used when data is read immediately after write and staleness is unacceptable.

**Q: What is write-back (write-behind) caching?**
> Write to cache only, then asynchronously flush to database. Fast writes. Risk of data loss if cache crashes before flush. Used for analytics counters in VoiceGenie where losing a few events is acceptable.

**Q: What is cache eviction and what are common policies?**
> When cache is full, evict entries to make room:
> - **LRU** (Least Recently Used): remove entry not accessed for the longest time. Most common. Redis default.
> - **LFU** (Least Frequently Used): remove entry accessed fewest times.
> - **FIFO**: remove oldest entry regardless of access pattern.
> - **TTL-based**: entries automatically expire after a set time.

**Q: What is cache invalidation and why is it hard?**
> Removing or updating stale cache entries when the underlying data changes. Hard because: (1) timing — cache and DB can be briefly inconsistent, (2) race conditions — two processes update simultaneously, (3) distributed caches — invalidation must propagate to all nodes. Phil Karlton: "There are only two hard things in computer science: cache invalidation and naming things."

**Q: What is the hot key problem?**
> One cache key receives disproportionately more traffic than others (celebrity profile, trending news). Can overload a single cache node. Solutions: local in-memory cache in app servers for that key, key replication (store under multiple keys with consistent hashing), read replicas for that shard.

**Q: What is distributed caching?**
> Cache spread across multiple nodes. Advantages over local in-memory cache: shared across all app servers (consistency), survives individual server restarts, can store more data than one machine's RAM. VoiceGenie uses Redis Cluster — 6 shards, 3 replicas each. Session data is sharded by session_id hash.

**Q: What is consistent hashing and why is it used for caching?**
> A hashing algorithm where adding/removing a node only remaps a fraction of keys (1/n), instead of all keys. Regular modulo hashing: add one node, almost all keys move — cache invalidated. Consistent hashing: add one node, only keys from that node's predecessor move. VoiceGenie uses this for Redis Cluster key distribution.

---

## 10. Databases — Deep Dive

**Q: What are ACID properties?**
> - **Atomicity**: transaction is all-or-nothing. If payment fails mid-way, entire transaction rolls back.
> - **Consistency**: database moves from one valid state to another. No rule violations.
> - **Isolation**: concurrent transactions don't interfere with each other.
> - **Durability**: committed transactions survive crashes (written to disk/WAL).
> PostgreSQL fully supports ACID. VoiceGenie uses it for user profiles and reminders where data integrity is critical.

**Q: What is BASE?**
> Alternative to ACID for distributed NoSQL systems:
> - **Basically Available**: system is always available (may return stale data)
> - **Soft State**: data may change over time due to eventual consistency
> - **Eventually Consistent**: system will become consistent given enough time
> MongoDB and Cassandra follow BASE. VoiceGenie's MongoDB interaction history is eventually consistent — a slight delay in seeing latest interactions is acceptable.

**Q: What is sharding?**
> Horizontal partitioning — splitting data across multiple database instances (shards). Each shard holds a subset of the data. VoiceGenie shards MongoDB by `user_id` hash — user 1's interactions go to shard A, user 2's to shard B. No single server holds all data.

**Q: What are the common sharding strategies?**
> - **Hash-based**: hash the key, assign to shard by hash value. Even distribution. Can't do range queries.
> - **Range-based**: shard A holds user_id 1–1M, shard B holds 1M–2M. Supports range queries. Risk of hotspots.
> - **Geographic**: shard by region. Indian users go to Mumbai shard. Good for latency compliance.
> - **Directory-based**: a lookup table maps each key to its shard. Flexible but adds lookup overhead.

**Q: What is replication?**
> Copying data to multiple database nodes. Two models:
> - **Primary-Replica**: one primary accepts writes, replicas receive copies and serve reads. VoiceGenie PostgreSQL: 1 primary + 2 read replicas.
> - **Multi-primary**: multiple nodes accept writes. Complex conflict resolution needed.

**Q: What is replication lag?**
> Delay between a write on the primary and it appearing on the replica. Usually milliseconds. Problem: a user writes a preference, then immediately reads it from a replica that hasn't received the update yet — stale read. Solution: route critical reads to primary, or use synchronous replication for critical data.

**Q: When would you choose SQL over NoSQL?**
> SQL: structured data with relationships, need ACID transactions (financial data), complex queries with joins, strong schema enforcement. VoiceGenie uses PostgreSQL for user profiles, devices, and reminders — all structured, relational, and needing ACID.

**Q: When would you choose NoSQL?**
> Flexible/evolving schema, high write throughput, horizontal scaling needed, document/key-value data model fits. VoiceGenie uses MongoDB for interaction history — schema varies per intent, write volume is very high, and horizontal sharding is needed.

**Q: What is a write-ahead log (WAL)?**
> A log where every change is recorded before being applied to the database. Ensures durability — if the server crashes mid-write, WAL is replayed on recovery. Also how replication works — replicas replay the primary's WAL stream.

**Q: What is an N+1 query problem?**
> Fetch 100 users (1 query), then fetch each user's interactions separately (100 queries) = 101 queries. Fix: use JOIN or batch fetch. Very common ORM bug. At VoiceGenie scale — 10M users — this would be catastrophic.

**Q: What is connection pooling?**
> Maintaining a pool of database connections that are reused across requests. Opening a new DB connection takes 10–50ms. A pool keeps connections open and ready. VoiceGenie uses PgBouncer for PostgreSQL — without it, 10M concurrent users would exhaust the DB connection limit.

---

## 11. Distributed Systems Concepts

**Q: What is a distributed system?**
> A system where components run on multiple networked computers and coordinate to appear as a single coherent system. VoiceGenie is distributed — STT, NLU, skill services, and databases all run on different machines.

**Q: What is the fallacies of distributed computing?**
> 8 false assumptions developers make: (1) network is reliable, (2) latency is zero, (3) bandwidth is infinite, (4) network is secure, (5) topology doesn't change, (6) there's one administrator, (7) transport cost is zero, (8) network is homogeneous. VoiceGenie's architecture accounts for all 8.

**Q: What is a distributed transaction and why is it hard?**
> A transaction spanning multiple services/databases. If service A commits but service B fails, you have partial state. 2PC (Two-Phase Commit) solves this but is slow and blocks resources. VoiceGenie uses the Saga pattern instead.

**Q: What is the Saga pattern?**
> A sequence of local transactions, each publishing an event that triggers the next. On failure, compensating transactions undo previous steps. VoiceGenie reminder creation: (1) create reminder record → (2) schedule notification → (3) confirm to user. If step 2 fails, a compensating transaction deletes the reminder record.

**Q: What is idempotency?**
> An operation that produces the same result regardless of how many times it's called. Critical in distributed systems where networks retry failed requests. "Set alarm for 7 AM" should create one alarm even if the request is sent 3 times (due to retries). VoiceGenie uses idempotency keys — unique request IDs. Server ignores duplicate requests with the same ID.

**Q: What is a distributed lock?**
> A lock shared across multiple servers to prevent concurrent access to a shared resource. Redis `SETNX` (SET if Not eXists) with an expiry TTL. Example: two API servers shouldn't both try to send the same reminder notification. VoiceGenie uses Redis-based locks for reminder dispatch.

**Q: What is leader election?**
> In a distributed cluster, one node is elected "leader" to coordinate decisions. Other nodes are followers. Raft algorithm is used by etcd and Kubernetes. Used in VoiceGenie's Redis Cluster and Kafka broker coordination.

**Q: What is a heartbeat?**
> A periodic signal a node sends to indicate it's alive. If the leader stops sending heartbeats, followers elect a new leader. Timeout = declare node dead and trigger failover.

---

---

## 12. Message Queues & Event Streaming

**Q: What is a message queue?**
> A system that stores messages from producers and delivers them to consumers. Decouples services — producers don't need to know about consumers, and consumers process at their own pace. VoiceGenie uses Kafka for analytics events, smart home commands, and audit logging.

**Q: What is the difference between a queue and a topic (Kafka)?**
> Queue (RabbitMQ): each message consumed by one consumer, then deleted. Point-to-point.
> Topic (Kafka): messages stored in an immutable log. Multiple consumer groups can independently read the same message. VoiceGenie's "intent_classified" topic is consumed by both the skill dispatcher and the analytics service simultaneously.

**Q: What is a Dead Letter Queue (DLQ)?**
> A special queue that receives messages that failed to process after maximum retries. Instead of losing failed messages, they go to DLQ for investigation. VoiceGenie: if a reminder notification fails 3 times (phone is off), it goes to DLQ. Operations team monitors and can replay when the user is online.

**Q: What is Pub/Sub?**
> Publish-Subscribe pattern. Publishers emit events to a topic without knowing subscribers. Subscribers register interest in topics and receive events. Loose coupling — new subscribers can be added without changing publishers. VoiceGenie: "alarm_triggered" event published once, consumed by notification service, analytics service, and user activity tracker independently.

**Q: What guarantees does Kafka provide?**
> - **At-least-once** (default): message delivered at least once, may duplicate. Consumer must be idempotent.
> - **At-most-once**: no duplicates but may lose messages. Acceptable for metrics.
> - **Exactly-once**: no duplicates, no loss. Requires Kafka transactions. Slower. Used for financial events.
> - **Ordering**: guaranteed within a partition, not across partitions.

**Q: What are Kafka partitions?**
> Each topic is split into partitions for parallelism. Each partition is an ordered log. Multiple consumers in a group each handle different partitions concurrently. VoiceGenie's analytics topic has 20 partitions — 20 consumer pods process events in parallel.

**Q: What happens when a producer is faster than consumers?**
> Queue/topic backlog grows. Solutions: (1) add more consumers (scale out), (2) back pressure — signal producer to slow down, (3) increase consumer processing speed, (4) dead letter queue for messages exceeding max age.

**Q: Why is Kafka preferred over RabbitMQ for large-scale systems?**
> Kafka persists messages to disk (durable, replayable). RabbitMQ deletes after consumption. Kafka handles millions of messages/sec. Kafka supports replay — reprocess historical events for new analytics. VoiceGenie uses Kafka so interaction events can be replayed to retrain NLU models.

---

## 13. Load Balancing

**Q: What is a load balancer and why is it needed?**
> Distributes incoming traffic across multiple servers. Without it, one server gets all traffic while others are idle. Provides: horizontal scalability, high availability (reroutes if a server fails), health checking.

**Q: What is Layer 4 vs Layer 7 load balancing?**
> L4 (Transport): routes based on IP and TCP port. Fast, no packet inspection. Can't route by URL path or headers.
> L7 (Application): routes based on HTTP headers, URL, cookies, content. Slower but smarter. VoiceGenie uses L7 — WebSocket audio streams go to Audio Ingestion, REST calls go to the appropriate service.

**Q: What is sticky sessions (session affinity)?**
> Ensuring requests from the same client always go to the same server. Required for VoiceGenie's WebSocket audio streams — if a stream is re-routed mid-session, the audio context is lost. Implemented using IP hash or cookie-based routing.

**Q: What happens if the load balancer itself fails?**
> It becomes a SPOF. Solution: run two load balancers in active-active or active-passive pair. Use a floating IP (Virtual IP) — if primary LB fails, the VIP moves to secondary within seconds. AWS ALB and Cloudflare LB are inherently redundant managed services.

**Q: What is health checking?**
> Load balancer periodically sends requests to each backend to verify it's alive and healthy. If a backend fails health checks, LB stops routing traffic to it. VoiceGenie's LB checks `/health` endpoint every 10 seconds. Two consecutive failures → remove from rotation.

---

## 14. Security & Authentication

**Q: What is OAuth 2.0?**
> An authorization framework where a user grants limited access to their resources to a third-party app without sharing their password. "Login with Google" uses OAuth 2.0. VoiceGenie uses OAuth 2.0 so users can log in with their Google or Apple account — VoiceGenie never sees their password.

**Q: What is JWT (JSON Web Token)?**
> A compact, self-contained token containing user identity and claims, digitally signed. Structure: `header.payload.signature`. The API Gateway verifies the signature without querying a database. Contains: user_id, device_id, expiry timestamp. VoiceGenie issues JWTs with 15-minute expiry + refresh tokens.

**Q: What happens if a JWT is stolen?**
> Attacker can impersonate the user until expiry. Mitigations: short expiry (15 min), refresh token rotation (old token invalidated when refreshed), device fingerprinting (reject tokens from unknown devices), token blacklist for immediate revocation (requires Redis lookup though).

**Q: What is the difference between authentication and authorization?**
> Authentication = proving who you are (login, JWT validation). Authorization = what you're allowed to do (permissions, roles). VoiceGenie authenticates every WebSocket connection via JWT. Authorization controls which devices can control which smart home rooms.

**Q: What is SQL injection and how is it prevented?**
> Attacker inserts malicious SQL into input: `'; DROP TABLE users; --`. If query is `"SELECT * FROM users WHERE name = '" + input + "'"`, attacker drops the table. Prevention: parameterized queries / prepared statements. VoiceGenie never concatenates user input into SQL strings.

**Q: What is HTTPS and why is it required for VoiceGenie?**
> HTTP over TLS — encrypted, authenticated communication. Audio streams contain private voice data. Without HTTPS, a man-in-the-middle attacker on a WiFi network could capture all voice commands. VoiceGenie enforces TLS 1.3 and rejects HTTP connections.

**Q: What is rate limiting and how is it implemented?**
> Restricting how many requests a client can make in a time window. Prevents abuse and DDoS. VoiceGenie: 60 voice requests/minute per user. Redis atomic counter: `INCR user:42:2024061810` (key per user per minute bucket). If counter > 60, return HTTP 429. Counter expires automatically after 60 seconds.

**Q: What is a DDoS attack and how does VoiceGenie defend against it?**
> Distributed Denial of Service — flood the server with requests from thousands of machines to exhaust resources. VoiceGenie defends with: Cloudflare DDoS protection at the edge, rate limiting at the API Gateway, CAPTCHA for suspicious traffic patterns, and auto-scaling to absorb burst traffic.

**Q: What data should never be logged?**
> Passwords, auth tokens, credit card numbers, raw audio, full user transcripts (privacy), PII like phone numbers and email in raw form. VoiceGenie logs intent and anonymized entity types — never the raw transcript in production.

---

## 15. Microservices & Architecture Patterns

**Q: What is the Strangler Fig pattern?**
> Migrating a monolith to microservices incrementally. New features are built as microservices. Existing monolith functionality is gradually replaced ("strangled") one piece at a time. The monolith is never rewritten in one big effort — too risky. This is how Netflix and Amazon migrated their monoliths.

**Q: What is CQRS?**
> Command Query Responsibility Segregation — separate write operations (commands that change state) from read operations (queries). Write model is normalized for consistency; read model is denormalized for performance. Kept in sync via events. VoiceGenie analytics dashboard uses CQRS — writes go to MongoDB, a ClickHouse read replica is maintained for fast dashboard queries.

**Q: What is Event Sourcing?**
> Store every event (state change) rather than current state. State is reconstructed by replaying events. Full audit history, easy rollback, enables temporal queries ("what was the state at 3 PM yesterday?"). Complex to query current state. VoiceGenie could use this for smart home device state — every on/off event stored, current state derived by replaying.

**Q: What is the Sidecar pattern?**
> A helper container deployed alongside the main service container in the same Kubernetes pod. Handles cross-cutting concerns (logging, monitoring, service mesh proxy, TLS) without modifying the main service. Istio/Envoy uses sidecars — every VoiceGenie microservice pod has an Envoy sidecar handling all network traffic.

**Q: What is the Bulkhead pattern?**
> Isolate resources into pools so one failing component doesn't exhaust all resources. Like a ship's bulkheads. VoiceGenie: each skill service has its own thread pool. If Music Service is slow and fills its thread pool, it doesn't affect Reminder Service's thread pool.

**Q: What is service discovery?**
> How microservices find each other's network addresses. Static IPs don't work — pods scale up/down with dynamic IPs. Solutions: (1) Client-side discovery (Eureka) — service registry, client looks up address. (2) Server-side discovery (Kubernetes DNS) — k8s assigns stable DNS names to services. VoiceGenie uses Kubernetes DNS: `http://music-service:8080`.

**Q: What is an idempotency key?**
> A unique ID sent with requests that the server uses to detect and ignore duplicates. Client generates a UUID for each voice request. If the request is retried due to network failure, the server recognizes the duplicate ID and returns the same response without re-executing. Prevents duplicate alarms, duplicate payments.

---

## 16. CAP Theorem & Consistency

**Q: Explain the CAP Theorem.**
> A distributed system can only guarantee 2 of 3 properties simultaneously:
> - **Consistency (C)**: every read returns the most recent write
> - **Availability (A)**: every request receives a response (not necessarily latest data)
> - **Partition Tolerance (P)**: system continues operating despite network partitions
> In practice, P is non-negotiable (networks always partition eventually). So the real choice is CP vs AP.

**Q: Why can't you have all three?**
> During a network partition, you must choose: do you return stale data (AP) or refuse to respond until consistency is ensured (CP)? You cannot return fresh data AND remain available when nodes can't communicate.

**Q: Where does VoiceGenie fall in CAP?**
> - **Session state (Redis)**: AP — slightly stale context is acceptable; availability is critical for pipeline flow.
> - **User profiles (PostgreSQL)**: CP — consistent user preferences are essential; brief unavailability is acceptable.
> - **Interaction history (MongoDB)**: AP — eventual consistency fine; availability and write throughput prioritized.

**Q: What is eventual consistency?**
> Given enough time without new updates, all replicas will converge to the same value. Not immediately consistent. Acceptable when slight staleness doesn't cause problems. DNS is eventually consistent — a new IP takes minutes to propagate. VoiceGenie's interaction history MongoDB is eventually consistent.

**Q: What is strong consistency?**
> Every read returns the most recent write. Requires coordination between all replicas before acknowledging a write. Slower but correct. PostgreSQL with synchronous replication provides strong consistency. Used for VoiceGenie user profiles and reminders.

**Q: What is linearizability?**
> The strongest consistency model — every operation appears to take effect instantaneously at some point between its start and end. As if there's a single copy of the data. PostgreSQL serializable isolation achieves this.

---

---

## 17. Monitoring, Logging & Reliability

**Q: What is the difference between logging and metrics?**
> **Logs**: timestamped records of discrete events. "User 42 requested intent set_alarm at 10:23:45." Rich detail, large volume, good for debugging.
> **Metrics**: numerical measurements over time. "Average STT latency: 87ms, 99th percentile: 210ms." Good for alerting, dashboards, trending.
> VoiceGenie uses both: Prometheus for metrics, structured JSON logs shipped to Elasticsearch.

**Q: What is distributed tracing?**
> Tracking a request as it flows through multiple microservices, assigning a unique trace ID. Each service adds a span (start time, end time, metadata). Helps identify which service is causing latency. VoiceGenie uses Jaeger or AWS X-Ray — a trace ID is set at the API Gateway and propagated through STT → NLU → Dispatcher → Skill Service.

**Q: What metrics would you monitor for VoiceGenie?**
> - **Latency**: p50, p95, p99 for each pipeline stage
> - **Error rate**: percentage of failed intent classifications
> - **STT accuracy**: confidence score distribution
> - **Queue depth**: Kafka consumer lag (indicates processing backlog)
> - **Cache hit rate**: Redis hit/miss ratio
> - **Throughput**: requests per second per service
> - **GPU utilization**: for STT and NLU inference pods
> - **Session count**: active WebSocket connections

**Q: What is an SLI, SLO, SLA?**
> - **SLI** (Service Level Indicator): measured metric. "p99 response latency = 245ms"
> - **SLO** (Service Level Objective): internal target. "p99 latency < 300ms for 99.9% of requests"
> - **SLA** (Service Level Agreement): external contract with consequences. "99.9% uptime guaranteed or 10% service credit"
> VoiceGenie's engineering team works to maintain SLOs with buffer below SLA thresholds.

**Q: What is a canary deployment?**
> Deploy new version to a small slice of traffic (1-5%) first. Monitor error rate, latency, and business metrics. If healthy, gradually increase to 100%. If errors spike, roll back instantly affecting only the canary slice. VoiceGenie uses canary deployments for NLU model updates.

**Q: What is blue-green deployment?**
> Two identical production environments (blue = live, green = new version). Test green, then switch all traffic from blue to green instantly. Zero downtime. Rollback = switch back to blue. Requires double infrastructure cost. VoiceGenie uses blue-green for major backend releases.

**Q: What is a postmortem?**
> A blameless document written after an incident. Covers: timeline, root cause, customer impact, what worked, what didn't, and action items. "Blameless" means focus on fixing the system, not punishing people. Improves reliability culture. Required for all P1 incidents at VoiceGenie.

**Q: What is the ELK Stack?**
> Elasticsearch + Logstash + Kibana. Logstash collects and processes logs. Elasticsearch indexes and stores them for fast search. Kibana provides dashboards and visualizations. VoiceGenie ships all microservice logs to ELK for centralized monitoring.

**Q: What is alerting and what makes a good alert?**
> Automated notification when a metric crosses a threshold. Good alerts are: actionable (someone can do something), rare (not alert fatigue), accurate (low false positive rate), and contextualized (tells you what to investigate). VoiceGenie alerts on: p99 latency > 280ms (approaching 300ms SLO), error rate > 0.1%, Kafka consumer lag > 10,000 messages.

---

## 18. REST APIs & HTTP

**Q: What is REST?**
> Representational State Transfer — architectural style for APIs. Constraints: stateless, client-server, cacheable, uniform interface, layered system. Uses HTTP verbs (GET, POST, PUT, DELETE) and resources (nouns, not verbs). VoiceGenie exposes a REST API for device registration and user preference management.

**Q: What are the HTTP methods and their semantics?**
> - **GET**: retrieve a resource. Safe (no side effects), idempotent.
> - **POST**: create a new resource. Not idempotent (calling twice creates two resources).
> - **PUT**: replace a resource entirely. Idempotent.
> - **PATCH**: partial update. Not necessarily idempotent.
> - **DELETE**: remove a resource. Idempotent.

**Q: What is idempotency in HTTP?**
> Calling an endpoint multiple times produces the same result. GET, PUT, DELETE are idempotent. POST is not. Important for retry logic — retrying an idempotent request is safe. VoiceGenie's "set preference" endpoint uses PUT — retrying won't create duplicate preferences.

**Q: What is API versioning and why is it important?**
> Including a version in the API URL or header (`/v1/users`, `/v2/users`). Allows old clients to keep working while new clients use improved APIs. Without versioning, breaking changes break all existing clients simultaneously. VoiceGenie uses URI versioning: `/api/v1/sessions`, `/api/v2/sessions`.

**Q: What is pagination and why is it needed?**
> Returning large result sets in pages instead of all at once. Without pagination, fetching a user's 10,000 interaction records would overwhelm client and server. VoiceGenie: `GET /api/v1/interactions?page=2&limit=50`. Implementations: offset-based (simple but slow at large offsets) or cursor-based (efficient, uses last seen ID).

**Q: What is CORS?**
> Cross-Origin Resource Sharing — browser security mechanism blocking requests to different domains unless explicitly allowed via headers. VoiceGenie API sets `Access-Control-Allow-Origin: https://voicegenie.com` — only the official web client can make cross-origin requests.

**Q: What are common HTTP status codes?**
> - 200 OK, 201 Created, 204 No Content
> - 301 Moved Permanently, 302 Found (redirect)
> - 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 409 Conflict, 429 Too Many Requests
> - 500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable, 504 Gateway Timeout

**Q: What is GraphQL and when would you use it over REST?**
> A query language for APIs where clients specify exactly what data they need. Avoids over-fetching (too much data) and under-fetching (multiple round trips for related data). Use when clients have varying data needs. REST is simpler for VoiceGenie's straightforward CRUD APIs; GraphQL would be overkill.

---

## 19. Python — System Design Concepts

**Q: How would you implement a simple rate limiter in Python using Redis?**
```python
import redis
import time

r = redis.Redis()

def is_rate_limited(user_id: str, limit: int = 60) -> bool:
    """Returns True if user has exceeded limit requests per minute."""
    minute_bucket = int(time.time() // 60)
    key = f"rate:{user_id}:{minute_bucket}"
    count = r.incr(key)
    if count == 1:
        r.expire(key, 60)  # expire after 1 minute
    return count > limit
```

**Q: How would you implement a circuit breaker in Python?**
```python
import time
from enum import Enum

class State(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

class CircuitBreaker:
    def __init__(self, failure_threshold=5, timeout=30):
        self.failure_count = 0
        self.threshold = failure_threshold
        self.timeout = timeout
        self.state = State.CLOSED
        self.last_failure_time = None

    def call(self, func, *args, **kwargs):
        if self.state == State.OPEN:
            if time.time() - self.last_failure_time > self.timeout:
                self.state = State.HALF_OPEN
            else:
                raise Exception("Circuit is OPEN — service unavailable")
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e

    def _on_success(self):
        self.failure_count = 0
        self.state = State.CLOSED

    def _on_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.threshold:
            self.state = State.OPEN
```

**Q: How would you implement LRU Cache in Python?**
```python
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.cache = OrderedDict()  # maintains insertion order

    def get(self, key: str):
        if key not in self.cache:
            return None
        self.cache.move_to_end(key)  # mark as recently used
        return self.cache[key]

    def put(self, key: str, value):
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            self.cache.popitem(last=False)  # evict least recently used
```

**Q: What is a context manager and how is it used in system design?**
> A class implementing `__enter__` and `__exit__` for resource management. Used with `with` statement. Ensures cleanup happens even on exceptions — database connections, file handles, distributed locks.
```python
class DistributedLock:
    def __init__(self, redis_client, key, ttl=10):
        self.redis = redis_client
        self.key = key
        self.ttl = ttl

    def __enter__(self):
        acquired = self.redis.setnx(self.key, "locked")
        if not acquired:
            raise Exception("Could not acquire lock")
        self.redis.expire(self.key, self.ttl)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.redis.delete(self.key)

# Usage
with DistributedLock(redis_client, "reminder:send:42"):
    send_reminder(user_id=42)  # only one server executes this
```

**Q: What is async/await in Python and why does it matter for VoiceGenie?**
> `asyncio` allows concurrent I/O operations without threads. When one coroutine is waiting for a network response, another runs. For VoiceGenie: while waiting for the weather API response, the server can handle other voice requests. Critical for high-throughput I/O-bound workloads.
```python
import asyncio

async def process_voice_request(transcript: str) -> str:
    intent = await classify_intent(transcript)  # non-blocking NLU call
    response = await dispatch_intent(intent)    # non-blocking service call
    return response

async def handle_many_requests(transcripts):
    results = await asyncio.gather(*[
        process_voice_request(t) for t in transcripts
    ])
    return results
```

---

---

## 20. Quick-Fire Answers

### HTTP Status Codes
| Code | Meaning |
|---|---|
| 200 | OK |
| 201 | Created |
| 204 | No Content |
| 301 | Moved Permanently |
| 400 | Bad Request (client error) |
| 401 | Unauthorized (not authenticated) |
| 403 | Forbidden (authenticated, no permission) |
| 404 | Not Found |
| 409 | Conflict |
| 429 | Too Many Requests (rate limited) |
| 500 | Internal Server Error |
| 502 | Bad Gateway |
| 503 | Service Unavailable |
| 504 | Gateway Timeout |

### Default Ports
| Service | Port |
|---|---|
| HTTP | 80 |
| HTTPS | 443 |
| PostgreSQL | 5432 |
| MySQL | 3306 |
| MongoDB | 27017 |
| Redis | 6379 |
| Kafka | 9092 |
| Elasticsearch | 9200 |
| DNS | 53 (UDP) |
| SSH | 22 |

### Key Concepts — One Line Each
| Concept | Answer |
|---|---|
| CAP Theorem | Consistency, Availability, Partition Tolerance — pick 2 |
| Consistent Hashing | Minimizes key remapping when nodes are added/removed |
| Circuit Breaker | Stops calls to failing service to prevent cascade failure |
| Idempotency | Same operation, same result, no matter how many times called |
| Sharding | Horizontal partitioning of data across multiple DB instances |
| Replication | Copying data to multiple nodes for availability and read scale |
| Cache-aside | App checks cache, miss → fetch DB → populate cache → return |
| LRU Eviction | Remove least recently accessed item when cache is full |
| Saga Pattern | Chain of local transactions with compensating rollbacks on failure |
| Back Pressure | Slow down upstream when downstream can't keep up |
| Write-ahead Log | Log changes before applying — ensures crash recovery |
| Eventual Consistency | All replicas converge given time without new updates |
| Thundering Herd | Mass cache miss causing DB overload on popular key expiry |
| Dead Letter Queue | Queue for messages that failed processing after max retries |
| Leader Election | Choosing one node to coordinate — Raft algorithm |
| Service Mesh | Infrastructure layer for service-to-service networking (Istio) |
| CQRS | Separate read and write data models |
| Event Sourcing | Store events, not current state — replay to reconstruct |
| Blue-Green Deploy | Two identical envs, switch traffic instantly — zero downtime |
| Canary Deploy | Roll out to 5% of traffic first, monitor, then expand |

### VoiceGenie at a Glance
| Component | Technology |
|---|---|
| API Gateway | Kong / AWS API Gateway |
| Audio Streaming | WebSocket (TLS 1.3) |
| Speech-to-Text | OpenAI Whisper / DeepSpeech |
| NLU Engine | Fine-tuned BERT |
| Session Store | Redis Cluster |
| User Profiles | PostgreSQL + Read Replicas |
| Interaction History | MongoDB (sharded) |
| Event Streaming | Apache Kafka |
| Search/Analytics | Elasticsearch + ClickHouse |
| Container Orchestration | Kubernetes |
| Auto-scaling | KEDA (GPU queue depth) |
| Service Mesh | Istio + Envoy |
| Monitoring | Prometheus + Grafana |
| Logging | ELK Stack (Elasticsearch, Logstash, Kibana) |
| Tracing | Jaeger / AWS X-Ray |
| CDN | Cloudflare |
| Deployment | Multi-region (US, EU, Asia) |
| CI/CD | Canary + Blue-Green deployments |

---

## Last-Minute Tips

1. **Connect every answer to VoiceGenie.** The professor will be more impressed hearing "In VoiceGenie, we use consistent hashing for Redis Cluster key distribution" than a textbook answer.

2. **When in doubt, use the formula**: What is it → Why is it needed → How it works → Real-world example → How VoiceGenie uses it.

3. **Numbers to remember**:
   - End-to-end latency target: **< 300ms**
   - Concurrent users: **10 million**
   - Availability target: **99.99%** (52 min/year downtime)
   - Session TTL: **10 minutes**
   - Rate limit: **60 requests/minute per user**
   - Languages supported: **50+**
   - Redis Cluster: **6 shards, 3 replicas each**
   - Circuit breaker threshold: **5 failures → open**
   - Circuit breaker timeout: **30 seconds → half-open**

4. **Questions you should ask back** (shows depth):
   - "Are we optimizing for latency or throughput here?"
   - "Is this read-heavy or write-heavy workload?"
   - "What's the acceptable consistency model for this data?"

5. **Common trap questions**:
   - "Why not just use one big server?" → Vertical scaling has a ceiling, no fault tolerance
   - "Why not SQL for everything?" → MongoDB handles schema flexibility and write scale better for interaction history
   - "Why not REST for internal services?" → gRPC is 5-10x faster for internal calls, binary protocol, strongly typed

---

*All the best for your VIVA!*
*VoiceGenie Backend System Design | B.Tech CSE 2024-28 | ITM Skills University*

---

# EXTENDED SECTION — Sharding, ACID, Transactions & Advanced System Design

---

## SHARDING — Complete Deep Dive

**Q: What is sharding in simple terms?**
> Imagine you have a phone book with 1 billion entries. One book is too heavy to carry and too slow to search. So you split it — A–M in Book 1, N–Z in Book 2. That's sharding. Each "book" is a shard — an independent database instance holding a subset of the total data. No single machine holds everything.

**Q: Why can't you just use one very large database?**
> Three reasons:
> - **Storage limit**: a single machine has a maximum disk capacity
> - **Write throughput limit**: a single machine can only handle so many writes/second. At 10M users, VoiceGenie generates millions of interaction records per minute — one machine can't absorb that
> - **Single point of failure**: one machine goes down, everything is unavailable
> Sharding solves all three.

**Q: What is horizontal vs vertical partitioning?**
> - **Horizontal partitioning (sharding)**: split rows across multiple tables/databases. Users 1–1M on shard A, Users 1M–2M on shard B. Same schema, different data.
> - **Vertical partitioning**: split columns. User's basic info (id, name, email) in one table, user's large profile data (bio, preferences) in another. Keeps frequently accessed columns in a faster, smaller table.

**Q: What are the four main sharding strategies?**

**1. Hash-Based Sharding**
> Apply a hash function to the shard key, use modulo to assign to a shard.
> `shard = hash(user_id) % number_of_shards`
> - Pros: even distribution, no hotspots
> - Cons: can't do range queries, adding a shard requires rehashing all keys
> - VoiceGenie uses this for MongoDB interaction history — hash(user_id) % 6

**2. Range-Based Sharding**
> Split by ranges of the key value.
> user_id 1–1,000,000 → Shard A | 1,000,001–2,000,000 → Shard B
> - Pros: supports range queries ("all users registered in January")
> - Cons: hotspots — if user IDs are sequential, all new users go to the last shard

**3. Directory-Based Sharding**
> A lookup table maps each key to its shard.
> `lookup_table["user_42"] = shard_C`
> - Pros: flexible, any data distribution, easy to move data between shards
> - Cons: lookup table is a bottleneck and a SPOF, adds latency per query

**4. Geographic Sharding**
> Shard by user location. Indian users → Mumbai shard, US users → Virginia shard.
> - Pros: data residency compliance (GDPR requires EU user data in EU), lower latency
> - Cons: uneven distribution if one region has far more users

**Q: What is a shard key and why does its choice matter enormously?**
> The field used to determine which shard a record goes to. A bad shard key causes hotspots — one shard receiving 90% of traffic while others are idle.
> Bad choices for VoiceGenie:
> - `timestamp` → all new records go to the latest shard (monotonically increasing = hotspot)
> - `device_type` → "smartphone" has 99% of users, one shard explodes
> Good choice: `user_id` hash — uniformly distributed, most queries are per-user so no cross-shard joins needed

**Q: What is a hotspot shard and how do you fix it?**
> A shard receiving disproportionately more traffic than others. Causes: bad shard key, celebrity user (one user has 10M followers, all their data is one shard), seasonal traffic (Black Friday orders all timestamp-sharded to one shard).
> Fixes:
> - Add a random suffix to the shard key: `hash(user_id + random(1,10))` — spreads one hot user across 10 shards
> - Split the hot shard into sub-shards
> - Move the hot shard to a more powerful machine (temporary fix)

**Q: What is consistent hashing and why does it solve the resharding problem?**
> Regular hash sharding: `shard = hash(key) % N`. Adding one shard (N becomes N+1) — almost every key maps to a different shard. Massive data movement, cache invalidation.
> Consistent hashing: place both shards and keys on a virtual ring. Each key is served by the nearest shard clockwise on the ring. Adding a shard only takes keys from its immediate predecessor — only 1/N keys move.
> VoiceGenie's Redis Cluster uses consistent hashing — adding a 7th cache node only moves ~14% of keys, not all of them.

**Q: What is a virtual node (vnode) in consistent hashing?**
> Each physical shard is represented by multiple points on the ring (virtual nodes). Without vnodes, adding a shard only takes load from one neighbor, creating imbalance. With 150 vnodes per physical shard, load is spread evenly across all shards. Cassandra and Redis Cluster use vnodes.

**Q: What is cross-shard querying and why is it a problem?**
> A query that needs data from multiple shards. Example: "Find all users who spoke in Hindi AND set a reminder in the last 24 hours" — this data is spread across all shards.
> Problems: must query all shards and merge results (scatter-gather), slow, complex, no atomic transactions across shards.
> Solution: design queries and shard keys to avoid cross-shard operations. For VoiceGenie — almost all queries are per-user, so sharding by user_id means 99% of queries hit exactly one shard.

**Q: What is resharding?**
> Redistributing data across a new set of shards — usually when adding more shards to handle growth. Expensive operation: read from old shard, write to new shard, redirect traffic, then delete old data. Must be done without downtime. Consistent hashing minimizes the data that needs to move.

**Q: What is a shard vs a partition vs a replica?**
> - **Shard**: a subset of data for horizontal scaling. Shard A and Shard B together hold 100% of the data.
> - **Partition**: often used interchangeably with shard. In Kafka, a topic is split into partitions for parallel processing — each partition is an ordered log.
> - **Replica**: a copy of data for fault tolerance and read scaling. Shard A Primary + Shard A Replica — both hold the same data, one is backup.
> VoiceGenie MongoDB: 6 shards (each holds 1/6 of data), each shard has 3 replicas (same data, for availability).

---

## ACID — Complete Deep Dive

**Q: Break down ACID with a real VoiceGenie example for each property.**

**Atomicity — "All or Nothing"**
> A transaction either completes fully or not at all. No partial states.
> VoiceGenie example: when a user sets a reminder:
> 1. Insert reminder record into PostgreSQL
> 2. Schedule notification job
> 3. Log the interaction
> If step 2 fails, atomicity ensures step 1 is also rolled back — no orphaned reminder record with no notification.
> Implementation: database uses undo logs to rollback partial transactions on failure.

**Consistency — "Valid State to Valid State"**
> The database must go from one valid state to another, respecting all defined rules (constraints, foreign keys, triggers).
> VoiceGenie example: a reminder must have a valid `user_id` (foreign key constraint). If you try to create a reminder for user_id=99999 that doesn't exist in the users table, the transaction is rejected — consistency maintained.
> Consistency is partially the database's job (constraints) and partially the application's job (business rules).

**Isolation — "Concurrent Transactions Don't See Each Other Mid-Flight"**
> Concurrent transactions behave as if executed serially. One transaction can't read another's uncommitted changes.
> VoiceGenie example: two requests simultaneously try to check and update a user's subscription status. Without isolation, both read "free", both upgrade to "premium", double-charging the user. With isolation, one waits until the other commits.

**Isolation Levels** (important for viva):
> - **Read Uncommitted**: can read uncommitted changes (dirty reads). Fastest, least safe.
> - **Read Committed**: only read committed data. Default in PostgreSQL. Prevents dirty reads.
> - **Repeatable Read**: same query returns same results within transaction. Prevents dirty and non-repeatable reads.
> - **Serializable**: full isolation, transactions appear serial. Slowest, safest. VoiceGenie uses this for payment-related transactions.

**Durability — "Committed = Permanent"**
> Once a transaction commits, it survives crashes, power failures, and restarts.
> VoiceGenie example: user sets a 7 AM alarm and the server crashes at 6:59 AM. On restart, the alarm is still there and fires at 7 AM.
> Implementation: Write-Ahead Log (WAL) — changes are written to a durable log on disk before being applied to the database. On crash recovery, the WAL is replayed.

**Q: What is a dirty read?**
> Reading data written by a transaction that hasn't committed yet. If that transaction later rolls back, you read data that never officially existed.
> Example: Transaction A updates a balance from ₹100 to ₹500, not yet committed. Transaction B reads ₹500. Transaction A rolls back. Transaction B acted on data that never existed.
> Prevented by: Read Committed isolation level and above.

**Q: What is a non-repeatable read?**
> Within the same transaction, reading the same row twice returns different values because another transaction committed a change in between.
> Example: VoiceGenie transaction reads user's language preference as "en". Another transaction changes it to "hi" and commits. Same transaction reads again, now gets "hi". Inconsistent within one transaction.
> Prevented by: Repeatable Read isolation level and above.

**Q: What is a phantom read?**
> Within the same transaction, a query returns different rows on the second execution because another transaction inserted or deleted rows in between.
> Example: Transaction queries "all reminders for today" — returns 5 rows. Another transaction inserts a new reminder. Same query returns 6 rows. A "phantom" row appeared.
> Prevented by: Serializable isolation level only.

**Q: What is a deadlock?**
> Two transactions each waiting for a lock the other holds — neither can proceed.
> Transaction A holds lock on Row 1, wants Row 2.
> Transaction B holds lock on Row 2, wants Row 1.
> Both wait forever.
> Detection: database detects cycles in the lock wait graph and kills one transaction (victim), which is then retried.
> Prevention: always acquire locks in the same order across all transactions.

**Q: What is a two-phase commit (2PC)?**
> Protocol for atomic transactions across multiple databases/services.
> Phase 1 (Prepare): Coordinator asks all participants "can you commit?" Each participant writes to WAL and responds Yes/No.
> Phase 2 (Commit/Abort): If all say Yes, coordinator sends Commit. If any says No, coordinator sends Abort to all.
> Problem: if coordinator crashes after Phase 1, participants are stuck in prepared state — blocked indefinitely (blocking protocol).
> VoiceGenie uses Saga pattern instead of 2PC to avoid this blocking problem.

**Q: What is optimistic vs pessimistic locking?**
> **Pessimistic**: lock the row when you read it — no one else can modify it until you commit. Safe but reduces concurrency. Use when conflicts are frequent.
> `SELECT * FROM reminders WHERE id=42 FOR UPDATE;`
>
> **Optimistic**: don't lock on read. On write, check if the row changed since you read it (using a version number). If it changed, retry. Better concurrency, but requires retry logic. Use when conflicts are rare.
> VoiceGenie uses optimistic locking for user preference updates — conflicts are rare, high concurrency preferred.

**Q: What is MVCC (Multi-Version Concurrency Control)?**
> Database maintains multiple versions of each row. Readers see a consistent snapshot of the data at the moment their transaction started — they never block writers, writers never block readers.
> PostgreSQL uses MVCC. When you update a row, the old version is kept for readers who started before your update. Old versions are cleaned up by VACUUM.
> VoiceGenie benefits: high-concurrency reads (user preference lookups) never block the reminder scheduler writing new records.

**Q: When would you intentionally relax ACID guarantees?**
> When performance and availability matter more than strict consistency:
> - VoiceGenie interaction history: eventual consistency is fine. Losing one analytics event in a crash is acceptable.
> - Click counters, view counts: approximate counts are fine. Use Redis INCR (atomic but not durable) instead of PostgreSQL.
> - Session data: if session is lost on crash, user just re-authenticates. Not worth ACID overhead.
> Rule of thumb: use ACID where money, security, or critical user data is involved. Relax it for analytics and ephemeral data.

---

## TRANSACTIONS — Deep Dive

**Q: What is a database transaction?**
> A unit of work that is treated as a single operation — either all steps succeed and commit, or all steps fail and rollback. Groups multiple SQL statements into one atomic unit.
```sql
BEGIN;
  INSERT INTO reminders (user_id, time) VALUES (42, '07:00');
  UPDATE user_stats SET reminder_count = reminder_count + 1 WHERE user_id = 42;
COMMIT;
-- If either statement fails, ROLLBACK undoes both
```

**Q: What is a savepoint?**
> A named point within a transaction that you can partially rollback to without rolling back the entire transaction.
```sql
BEGIN;
  INSERT INTO reminders ... ;
  SAVEPOINT after_insert;
  UPDATE user_stats ... ;
  -- if this fails, rollback only to savepoint, not entire transaction
  ROLLBACK TO SAVEPOINT after_insert;
COMMIT;
```

**Q: What is transaction isolation and why does it have levels?**
> Full isolation (Serializable) = safest but slowest — transactions queue up. Weaker isolation = more concurrency but risk of anomalies (dirty reads, phantom reads). Database designers offer levels so engineers can choose the tradeoff appropriate for each operation.

**Q: What happens to a long-running transaction?**
> It holds locks on rows it's touched, blocking other transactions from accessing those rows. In PostgreSQL, long transactions also prevent VACUUM from cleaning up old row versions — table bloat. Best practice: keep transactions short. VoiceGenie reminder transactions complete in < 10ms.

---

## INDEXING — Deep Dive

**Q: What types of indexes exist?**
> - **B-Tree index**: default. Good for equality and range queries (`=`, `<`, `>`, `BETWEEN`, `LIKE 'prefix%'`). Balanced tree structure, O(log n) lookup.
> - **Hash index**: O(1) equality lookup only. Can't do range queries. Redis uses hash tables internally.
> - **GIN index** (Generalized Inverted Index): for arrays, JSONB, full-text search. VoiceGenie uses GIN on MongoDB's entity JSONB field.
> - **GiST index**: for geometric data, full-text search. Used for geographic queries (nearest restaurant).
> - **Partial index**: only indexes rows matching a condition. `CREATE INDEX ON reminders(user_id) WHERE status='pending'` — much smaller, faster.
> - **Composite index**: index on multiple columns. Column order matters — queries must use leftmost columns.

**Q: What is an index scan vs a sequential scan?**
> **Sequential scan**: read every row in the table. O(n). Used when no index exists or when the query returns > ~20% of the table (index overhead not worth it).
> **Index scan**: use index to find matching rows. O(log n) for B-tree. Used for selective queries (few matching rows).
> **Index-only scan**: all needed data is in the index itself — no need to read the actual table row. Fastest.

**Q: What is a covering index?**
> An index that contains all columns needed by a query — no need to access the actual table. VoiceGenie example:
> Query: `SELECT intent, confidence FROM interactions WHERE user_id = 42 ORDER BY timestamp DESC`
> Covering index: `CREATE INDEX ON interactions(user_id, timestamp DESC) INCLUDE (intent, confidence)`
> All query data in the index — zero table heap access.

**Q: Can indexes hurt performance?**
> Yes. Every index must be updated on every INSERT, UPDATE, DELETE — adds write overhead. Indexes consume disk space and RAM (buffer pool). Too many indexes on a write-heavy table (like VoiceGenie's interaction history) hurts write throughput. Rule: index columns used in WHERE, JOIN, ORDER BY. Don't index low-cardinality columns (gender: M/F — only 2 values, index useless).

---

## REPLICATION — Deep Dive

**Q: What is synchronous vs asynchronous replication?**
> **Synchronous**: primary waits for replica to confirm write before acknowledging to client. Zero data loss. Slower writes (adds replica's network round trip to every write).
> **Asynchronous**: primary acknowledges to client immediately, replicates in background. Faster writes. Small window of data loss if primary crashes before replica receives the update.
> VoiceGenie: user profiles → synchronous (can't lose preference changes). Interaction history → asynchronous (losing one analytics event is acceptable).

**Q: What is a read replica and when does it help?**
> A replica that only serves reads, never writes. Offloads read traffic from the primary. Effective when the workload is read-heavy (analytics dashboards, search, reporting). VoiceGenie's PostgreSQL primary handles writes; 2 read replicas handle user preference reads and analytics queries.

**Q: What is replication lag and how do you handle it?**
> The delay between a write on the primary and it being visible on replicas. Usually milliseconds, can be seconds under heavy load.
> Problem: user updates language preference → reads it back from replica → replica hasn't caught up → sees old value.
> Solutions:
> - **Read-your-writes consistency**: after a write, route that user's reads to primary for 1 second
> - **Sync replication for critical data**
> - **Include write timestamp in response**: client knows data written at T, only read from replica if replica lag < T

**Q: What is a primary failover?**
> Primary database crashes. One replica is promoted to primary. Process:
> 1. Monitor detects primary is down (heartbeat timeout)
> 2. Remaining replicas elect a new primary (candidate with least replication lag)
> 3. New primary starts accepting writes
> 4. Old replicas repoint to new primary
> Tools: Patroni (PostgreSQL), MHA (MySQL). Cloud: AWS RDS Multi-AZ does this automatically in ~60 seconds. VoiceGenie targets RTO < 60 seconds for database failover.

**Q: What is a split-brain scenario?**
> Network partition causes two nodes to both think they're the primary — both accept writes independently. When partition heals, they have conflicting data.
> Prevention: quorum — a node can only become primary if it gets acknowledgment from majority (N/2 + 1) of nodes. With 3 nodes, need 2 votes. A partitioned single node can't get 2 votes — it can't become primary alone.

---

## STORAGE ENGINES

**Q: What is a storage engine?**
> The component responsible for how data is physically stored and retrieved on disk. Different engines have different tradeoffs.

**Q: What is a B-Tree storage engine?**
> Default in PostgreSQL and MySQL InnoDB. Data pages organized as a balanced tree. Good for mixed read/write workloads, range queries. Random writes are scattered across disk — slower on spinning disks, fast on SSDs.

**Q: What is an LSM Tree (Log-Structured Merge Tree)?**
> Used by Cassandra, RocksDB, LevelDB. Writes go to an in-memory buffer (memtable), then flushed to disk as sorted files (SSTables). Reads merge multiple SSTables. Extremely fast sequential writes, slower reads (must check multiple SSTables). Great for write-heavy workloads. VoiceGenie's interaction history write pattern is a perfect fit for LSM.

**Q: What is a column-oriented storage?**
> Stores data by column rather than by row. Row store: all columns of a row are together. Column store: all values of one column are together.
> Why it matters for analytics: a query like "average confidence score across all interactions" only needs the confidence column — column store reads just that column, ignoring all others. Much less I/O.
> ClickHouse (used in VoiceGenie analytics) is column-oriented. PostgreSQL is row-oriented.

---

## CONCURRENCY CONTROL

**Q: What is a race condition in databases?**
> Two transactions read the same value, both decide to update it, both write — one update is lost.
> Example: VoiceGenie reminder count: Transaction A reads count=5, Transaction B reads count=5. A writes 6, B writes 6. Count should be 7 but is 6.
> Fix: `UPDATE user_stats SET count = count + 1 WHERE user_id = 42` — atomic increment, no race condition.

**Q: What is the lost update problem?**
> Same as above — one transaction's update overwrites another's without knowing about it. Fixed by optimistic locking (version check before update) or pessimistic locking (SELECT FOR UPDATE).

**Q: What is SELECT FOR UPDATE?**
> Acquires a row-level lock when reading, preventing other transactions from modifying the row until you commit.
```sql
BEGIN;
SELECT * FROM reminders WHERE id = 42 FOR UPDATE;
-- row is locked, no other transaction can modify it
UPDATE reminders SET status = 'triggered' WHERE id = 42;
COMMIT;
-- lock released
```
Used in VoiceGenie for reminder status transitions — prevent two workers from both triggering the same reminder.

---

## ADDITIONAL SYSTEM DESIGN CONCEPTS

**Q: What is the difference between a process and a thread?**
> **Process**: independent execution unit with its own memory space. Crash of one process doesn't affect others. Expensive to create and communicate between.
> **Thread**: lightweight execution unit sharing memory with other threads in the same process. Fast communication but a crash can affect the whole process. Race conditions if threads share mutable state.
> VoiceGenie's Python services use async (non-blocking I/O) rather than threads for concurrency — avoids Python's GIL (Global Interpreter Lock) limitations.

**Q: What is the difference between concurrency and parallelism?**
> **Concurrency**: dealing with multiple tasks at once by interleaving (one CPU switching between tasks). Like a chef preparing multiple dishes by switching between them.
> **Parallelism**: executing multiple tasks simultaneously on multiple CPUs. Like multiple chefs each working on one dish.
> VoiceGenie: async Python handles concurrency (I/O-bound voice requests). GPU cluster handles parallelism (multiple STT inferences simultaneously).

**Q: What is a connection pool and why is it critical at scale?**
> A pre-created pool of database connections that are reused across requests. Opening a new PostgreSQL connection takes 10–50ms and a TCP handshake + authentication. At 10M users, opening a new connection per request is catastrophic. Connection pool keeps 50–100 connections open and ready. PgBouncer for PostgreSQL, HikariCP for Java.

**Q: What is database connection exhaustion?**
> PostgreSQL has a `max_connections` limit (default 100–200). If 10M users each hold an open connection, it's impossible. Solution: connection pooling (PgBouncer keeps a small pool), and ensure transactions are short so connections are released quickly.

**Q: What is the N+1 query problem and how do you fix it?**
> Fetching N records then making 1 additional query per record = N+1 total queries.
> Example: fetch 100 sessions, then for each session fetch the user's name = 101 queries.
> Fix: JOIN or batch fetch.
```sql
-- Bad: N+1
SELECT * FROM sessions;  -- 1 query
-- then for each session:
SELECT name FROM users WHERE user_id = ?;  -- N queries

-- Good: JOIN
SELECT s.*, u.name FROM sessions s JOIN users u ON s.user_id = u.user_id;  -- 1 query
```

**Q: What is a materialized view?**
> A precomputed query result stored as a physical table, refreshed periodically. Trades storage space for query speed. VoiceGenie uses a materialized view for the analytics dashboard showing "top 10 intents per day" — refreshed every hour instead of running an expensive aggregation on millions of records in real time.

**Q: What is database partitioning vs sharding?**
> **Partitioning**: splitting a table within the same database instance. Managed by the database engine. Good for large tables, archive old data, improve query performance on subsets. PostgreSQL range partitioning by timestamp — old interaction records in old partitions can be archived to cold storage.
> **Sharding**: splitting data across multiple separate database instances (different machines). For scale beyond what one machine can handle.

**Q: What is time-series data and how should it be stored?**
> Data with a timestamp as the primary dimension. Metrics, logs, interaction history, IoT sensor readings. Characteristics: append-only (no updates to old data), queries are mostly time-range based, old data is queried less.
> Special databases: InfluxDB, TimescaleDB (PostgreSQL extension), ClickHouse. For VoiceGenie: Prometheus stores time-series metrics, ClickHouse stores time-series analytics events.

**Q: What is a bloom filter?**
> A probabilistic data structure that answers "is this element in the set?" with zero false negatives but possible false positives. Space-efficient — uses bits, not the actual data.
> Use case: before querying a database, check if a user_id even exists. If bloom filter says NO — definitely not in DB, skip the query. If YES — probably in DB (check to confirm). Saves DB reads.
> Cassandra uses bloom filters to avoid unnecessary SSTables disk reads.

**Q: What is a vector database and when is it relevant to VoiceGenie?**
> Stores and queries high-dimensional vector embeddings. Supports similarity search — "find the 10 most similar vectors to this one."
> Relevance to VoiceGenie: for the Q&A service, instead of keyword matching, convert user queries to embeddings and find the most semantically similar FAQ or knowledge base entry. Databases: Pinecone, Weaviate, Milvus, FAISS. This is how RAG (Retrieval-Augmented Generation) works.

**Q: What is data locality and why does it matter?**
> Keeping data that's accessed together physically close — on the same machine, same disk page, or same cache line. Reduces I/O. VoiceGenie shards by user_id so all of one user's interactions are on the same shard — a user's conversation history query hits one machine, not all 6 shards.

**Q: What is write amplification?**
> The ratio of actual data written to disk vs logical data written. In LSM trees, data is compacted and rewritten multiple times — a 1KB write might cause 10KB of disk I/O. Important for SSD lifespan. Trade-off: LSM trees have write amplification but excellent write throughput.

---

## COMMON VIVA TRAP QUESTIONS

**Q: "Redis is in-memory — what happens when the server restarts? All data is lost?"**
> Redis has two persistence options:
> - **RDB (Redis Database)**: periodic snapshots saved to disk. On restart, loads last snapshot. Some data loss (since last snapshot).
> - **AOF (Append-Only File)**: log every write command to disk. On restart, replay log. Near-zero data loss.
> VoiceGenie uses AOF for session data. In production, Redis Cluster ensures multiple replicas — a restart of one node loses nothing (replica promotes).

**Q: "Microservices solve everything — why doesn't everyone use them?"**
> They introduce significant complexity: distributed tracing, service discovery, network latency between services, distributed transactions, operational overhead (Kubernetes, service mesh), harder local development and debugging. A 3-person startup should not use microservices — the operational cost exceeds the benefit. Migrate when you feel the monolith's pain.

**Q: "NoSQL is better because it scales better — should everything use NoSQL?"**
> No. NoSQL sacrifices ACID transactions, complex query capabilities, and schema enforcement for scale and flexibility. If your data is relational and needs strong consistency (bank accounts, user identity, bookings), SQL is the right choice. VoiceGenie uses both — SQL where ACID matters, NoSQL where write scale and schema flexibility matter.

**Q: "If you shard by user_id, how do you do analytics across all users?"**
> Analytics queries are fundamentally cross-shard. Solutions:
> 1. **Separate analytics database**: stream all events to Kafka, consume into ClickHouse (no sharding for analytics, purpose-built for full-table scans)
> 2. **Scatter-gather**: query all shards in parallel, merge results at the application layer
> 3. **Pre-aggregated materialized views**: nightly batch job computes and stores aggregate metrics
> VoiceGenie uses option 1 — Kafka streams all interactions to ClickHouse for analytics, keeping the MongoDB shards optimized for per-user queries.

---
*Extended section added — Sharding, ACID, Transactions, Indexing, Replication, Storage Engines, Concurrency*
