# Mohammad Zohaib

**Undergraduate Researcher & Systems Engineer** — Agentic AI, Harness Engineering & On-Device ML  
B.Tech in Information Technology, Ajay Kumar Garg Engineering College (2023–2027) · Software Development Intern, [Hyperzod](https://www.hyperzod.com)

[Website](https://mohdzohaib.com) &nbsp;·&nbsp; [Writing](https://mzohaib.hashnode.dev) &nbsp;·&nbsp; [LinkedIn](https://www.linkedin.com/in/mohammad-zohaib-279794204/) &nbsp;·&nbsp; [X](https://x.com/zohaib_kt) &nbsp;·&nbsp; [Email](mailto:zohaibmohammad88@gmail.com)

---

I study how **environmental constraints, deterministic harnesses, and systems architecture** make AI agents reliable in production and on resource-constrained hardware. My work sits at the intersection of multi-agent orchestration, empirical agent safety benchmarks, and on-device machine learning.

### Research Interests

- **Agent Harness Engineering & Execution Safety** — Isolating the effect of capability-restricted tools, permission boundaries, and verification gates from prompt-level instructions.
- **Event-Driven Multi-Agent Systems** — Durable state, deterministic execution budgets, MCP tool boundaries, and multi-tenant isolation in production agent runtimes.
- **Edge & On-Device Machine Learning** — Low-footprint vision and language systems running locally under strict memory, latency, and privacy constraints.

---

### Selected Research & Benchmarks

**[Ratchet](https://github.com/zohaib-md/ratchet)** — *Harness Constraints vs. Prompt Rules in Autonomous Agents*  
Controlled empirical benchmark evaluating a fixed model across 10 sealed filesystem cleanup scenarios under four progressively stricter harness configurations (`V0` raw tools → `V1` prompt rules → `V2` permission-gated tools + dry-run → `V3` mandatory verification). Across 150 trials, catastrophic failures dropped from **10/60 (17%)** in `V0` to **0/30** in `V1`–`V3` while preserving **70–73%** task completion.

**[MiniSeek](https://github.com/zohaib-md/Miniseek)** — *Local-First Deterministic AI Agent Laboratory*  
Offline agent runtime engineered for Apple Silicon (M1, 8 GB unified memory) with zero third-party framework dependencies. Built entirely on the Python standard library to study deterministic harness behavior on edge hardware (**138 passing unit and integration tests**).

**A Lightweight MobileNetV3 Classifier for Pediatric Pneumonia Screening on Chest Radiographs** *(Manuscript, 2026)*  
Feasibility study of head-only transfer learning (66.9K trainable / 1.83M total parameters; 7.3 MB; 16.3 ms CPU inference) on the Kermany pediatric radiograph benchmark (5,856 images). Reports sensitivity (**99.74%**, 95% Wilson CI: 98.6–99.96%) alongside specificity (**20.5%** at default 0.5 threshold), CPU latency comparisons against ResNet-18, DenseNet-121, and ShuffleNetV2, and calibration requirements for low-resource clinics.

---

### Selected Systems & Open Source

| System | Description | Stack |
| :--- | :--- | :--- |
| **[Orchestra](https://github.com/zohaib-md/orchestra)** | Event-driven multi-agent orchestration engine built from scratch with centralized routing, isolated execution, and durable state. | TypeScript |
| **[ai-explainer](https://github.com/zohaib-md/ai-explainer)** | Interactive, scroll-driven visual explainer tracing how an autoregressive LLM generates a response end-to-end. | JavaScript |
| **[Jobbie](https://github.com/zohaib-md/jobbie)** | Privacy-first local CLI and agent skill for structured résumé onboarding, ATS keyword-gap evaluation, and application workflows (MIT). | JavaScript, CLI |
| **[UXRay](https://github.com/zohaib-md/UXRay)** | System-wide Android `AccessibilityService` HUD flagging manipulative UI dark patterns while excluding password and payment fields. | Kotlin, Android |
| **[JevPhishGuard](https://github.com/zohaib-md/JevPhishGuard)** | On-device SMS phishing classifier applying local OTP masking before batched structured inference. | Kotlin, Android |
| **[AvatarX](https://github.com/zohaib-md/AvatarX)** | Real-time on-device body tracking and digital identity application using MediaPipe and ML Kit. | Kotlin, Compose, ML |
| **[inbox-triage-agent](https://github.com/zohaib-md/inbox-triage-agent)** | Policy-constrained SaaS support triage agent built with Google ADK for human-in-the-loop drafting (10/10 evaluation suite passing). | Python, Google ADK |

---

### Experience & Education

- **Software Development Intern (Agentic AI & Integrations)** — [Hyperzod](https://www.hyperzod.com) *(Jun 2026 – Present)*  
  Architecting multi-tenant MCP servers, unified provider integration contracts (Zoho, Mailchimp, Bird), self-healing OAuth token refresh, per-provider rate limiting, and SSE / Redis Pub/Sub orchestration pipelines.
- **Android Developer Head** — Lettrblack *(Mar 2025 – Jun 2026)*  
  Led a 5-engineer Android and backend team shipping Clean Architecture Jetpack Compose clients backed by Spring Boot and PostgreSQL across authentication, wallet, streak, and content modules.
- **B.Tech, Information Technology** — Ajay Kumar Garg Engineering College *(2023 – 2027 · CGPA: 8.1/10)*  
  Selected for **AI Mobile Hackathon 2026** (Google for Developers & JetBrains); participant, **Google Solution Challenge 2025**.

---

### Selected Writing

- [Beyond the Model: Understanding the Architecture Behind AI Agents](https://mzohaib.hashnode.dev/beyond-the-model-understanding-the-architecture-behind-ai-agents) — *Hashnode*
- [The Secret Life of a Web Page (8-Part Systems Series)](https://mzohaib.hashnode.dev/part-8-of-the-secret-life-of-a-web-page-many-tabs-one-browser-and-why-one-crash-doesn-t-kill-them-all) — Browser multi-process architecture, JS engines, layout, and rendering pipelines

---

### Technical Foundations

| Area | Technologies |
| :--- | :--- |
| **AI & Agent Systems** | Multi-Agent Orchestration, MCP Servers, Tool-Calling (ReAct) Runtimes, Harness Engineering, Evals, PyTorch, MediaPipe |
| **Languages** | Python, Kotlin, Java, TypeScript, JavaScript, SQL, PHP |
| **Backend & Systems** | Django / DRF, Laravel, Node.js, PostgreSQL, Redis (Caching, Pub/Sub), SSE, OAuth2, Rate Limiting, Multi-Tenancy |
| **Mobile & Frontend** | Android SDK, Jetpack Compose, Clean Architecture, Hilt DI, RoomDB, Next.js, Vue.js, Docker, GitHub Actions |
