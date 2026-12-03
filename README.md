# All-in-One

Local model inference, persistent AI agent runtimes, collective memory hubs, and self-evolution repository index. Designed to pair with `Kratos` via `kratos-all-in-one`.

All 23 upstream repositories are pinned as Git submodules by exact commit SHA so cloning this index stays lightweight and reproducible.

## Repositories (23)

| Repository | Category | Footprint | Local clone state | Purpose |
|---|---|---|---|---|
| `a-evolve` | `evolution_infra` | `light` | `complete` | Filesystem-contract agent evolution engine (AgentWorkspace, Solver, Observer, Evolver, Git rollback) |
| `agent-zero` | `agent_runtime` | `medium` | `complete` | Dockerized Linux desktop agent with browser DOM annotation, cowork, skills, and plugins |
| `aider` | `coding_agent` | `light` | `complete` | Terminal git-aware AI pair programmer |
| `airllm` | `inference` | `medium` | `complete` | Low-VRAM (4-12 GB) layer-wise and MoE per-expert streaming inference for 70B-2.8T models |
| `deep-neuroevolution` | `rl_evolution` | `medium` | `complete` | Distributed Evolution Strategies and DeepGA for neural RL policies |
| `devika` | `coding_agent` | `light` | `experimental_prototype` | Early experimental AI software engineer prototype (incomplete features) |
| `EvoAgentX` | `workflow_evolution` | `medium` | `complete` | Automatic multi-agent workflow DAG builder, HITL interceptor, and TextGrad/MIPRO/AFlow/MAP-Elites optimizers |
| `evolver` | `evolution_infra` | `light` | `complete` | Node.js GEP protocol self-evolution engine encoding runtime history into Gene and Capsule assets |
| `gpt4free` | `inference_unofficial` | `light` | `dev_only_unofficial` | Multi-provider unofficial LLM/media aggregator (unstable for production; dev prototyping only) |
| `hermes-agent` | `agent_runtime` | `light` | `complete` | Persistent multi-platform agent with subagents, cron, Python RPC scripting, FTS5 recall, and skill learning |
| `intercode` | `eval_sandbox` | `medium` | `complete` | Dockerized interactive Bash/SQL/Python benchmark environments with execution feedback |
| `kimi-k3-in-c` | `inference` | `medium` | `complete` | Portable C99 CPU inference engine running 2.78T Kimi K3 in ~8 GB RAM without GPUs |
| `ollama` | `inference` | `medium` | `complete` | Local GGUF/model runner with OpenAI-compatible HTTP API |
| `openevolve` | `code_evolution` | `light` | `complete` | Evolutionary coding agent optimizing algorithms, math, and GPU kernels against evaluators |
| `OpenHands` | `agent_runtime` | `medium` | `complete` | Self-hosted Agent Canvas control center for coding agents across local, Docker, and cloud ACP backends |
| `ouroboros` | `self_modifying_agent` | `light` | `complete` | Constitution-driven (BIBLE.md) persistent self-modifying agent with review gates and git continuity |
| `self_improving_coding_agent` | `code_evolution` | `medium` | `complete` | Dockerized iterative coding agent evaluating benchmarks, archiving scores, and editing its own code |
| `sia` | `hybrid_evolution` | `medium` | `complete` | Meta/Target/Feedback loop updating both task-agent harness code and model weights |
| `SuperAGI` | `agent_runtime` | `medium` | `legacy_stack` | Older Celery/Postgres/GUI autonomous agent runner |
| `superpowers` | `workflow_skills` | `tiny` | `complete` | Composable engineering skills enforcing spec, plan, red/green TDD, and subagent review |
| `textgrad` | `prompt_optimization` | `light` | `complete` | PyTorch-like automatic differentiation via LLM textual feedback gradients |
| `ultron` | `collective_intelligence` | `medium` | `complete` | FastAPI Memory Hub, Skill Hub (clustering/crystallization), Harness Hub, and Trajectory Hub (Twinkle SFT) |
| `voyager` | `skill_library` | `light` | `complete` | Automatic curriculum, vector-indexed executable skill library, and error-feedback refinement loop |

## Selective checkout (low disk and RAM)

Avoid initializing every heavy submodule at once on constrained machines:

```bash
# Clone the index only (tiny download)
git clone https://github.com/Mr-Nobody-Anonymous/All-in-One.git
cd All-in-One

# Initialize only the modules you need
git submodule update --init --depth 1 <repo-name>
```

Check `repos.manifest.json` for upstream URLs, pinned commits, resource footprints, and notes on incomplete or docs-only repositories.
