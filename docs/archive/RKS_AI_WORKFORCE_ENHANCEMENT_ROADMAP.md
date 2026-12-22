# RKS AI Workforce Enhancement Roadmap

1. **Completed Foundation (Today):**
   - Deployed 4-Layer Company Memory (`L1`–`L4` in `memory_entries`) integrated with `knowledge_chunks` & `ai_ceo.py`.
   - Deployed Durable Mission Engine (`16` lifecycle states in `missions`), CEO -> Dept Lead -> Specialist delegation (`mission_steps`), and 7-stage `THINK -> SELECT_TOOL -> CHECK_PERMISSION -> EXECUTE -> OBSERVE -> VALIDATE -> COMPLETE` (`TAO`) loop.
   - Deployed 12-Domain Reusable Skill Registry (`skill_definitions`) and Real Measured Agent Performance (`compute_agent_performance`).
2. **Next Operational Phase (Staging / Post-Credentials):**
   - Configure `GEMINI_API_KEY` and `DEEPSEEK_API_KEY` (within `₹20,000` AI monthly cap) to upgrade selected creative/reasoning Wave-1 agents from deterministic execution to live LLM synthesis.
   - Move bounded worker queue onto Redis (`REDIS_URL`) inside AWS `t3.large` Docker Compose for cross-process parallel specialist execution.
3. **Hard Guardrails Preserved:** Strictly `100` agents, `10` canonical departments, `10` supervisory seats (`H01`–`H10`), concurrency default `5`, zero raw shell execution, and backend-enforced HITL approval gates.
