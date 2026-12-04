# All-in-One: Self-Evolving AI Runtime and Optimizer Stack

`All-in-One` (`all-in-one-ai`) combines 23 open-source model serving, coding agent, collective memory, and self-improvement repositories into one installable Python package. Instead of treating an AI assistant as a static prompt wrapper, this repository wires together local inference, persistent tool execution, SQLite FTS5 memory, skill crystallization, and iterative code/prompt/weight evolution.

Pairs with [Kratos](https://github.com/Mr-Nobody-Anonymous/Kratos) inside [kratos-all-in-one](https://github.com/Mr-Nobody-Anonymous/kratos-all-in-one), or installs and runs standalone.

## How the smart AI loop works

```
+-------------------------------------------------------------------+
| 1. LOCAL & LOW-VRAM INFERENCE                                     |
|    ollama (GGUF API) | airllm (4-12 GB streaming) | kimi-k3-in-c  |
+---------------------------------^---------------------------------+
                                  | OpenAI-compatible HTTP
+---------------------------------v---------------------------------+
| 2. PERSISTENT RUNTIME, CODING WORKERS & SANDBOXES                 |
|    hermes-agent | OpenHands | agent-zero | aider | EvoAgentX      |
|    ouroboros (BIBLE.md constitution) | superpowers | intercode    |
+---------------------------------^---------------------------------+
                                  | Trajectories & FTS5 recall
+---------------------------------v---------------------------------+
| 3. COLLECTIVE MEMORY & SELF-EVOLUTION                             |
|    ultron (Memory/Skill/Harness Hubs) | a-evolve (AgentWorkspace) |
|    voyager (skill library) | evolver (GEP genes) | textgrad       |
|    openevolve | sia | self_improving_coding_agent | deep-neuroevo |
+-------------------------------------------------------------------+
```

1. **Local inference (`ollama`, `airllm`, `kimi-k3-in-c`)**: Serves models locally on consumer GPUs or CPU/RAM without cloud lock-in. (`gpt4free` is included as a dev-only reference and disabled by default.)
2. **Execution and sandboxing (`hermes-agent`, `OpenHands`, `agent-zero`, `aider`, `intercode`)**: Runs multi-step agent loops, browser/OS automation, git-aware code edits, and Dockerized coding benchmarks.
3. **Memory and skill crystallization (`ultron`, `a-evolve`, `voyager`, `evolver`)**: Indexes past runs in SQLite FTS5 and promotes repeated successful patterns into reusable `SKILL.md` modules and compact strategy genes.
4. **Sequential offline optimization (`textgrad`, `openevolve`, `sia`, `EvoAgentX`, `self_improving_coding_agent`, `deep-neuroevolution`)**: Improves prompts, algorithms, harness code, and policy weights one target at a time so 16 GB RAM machines stay responsive.
5. **Constitutional safety (`ouroboros`, `AllInOneRuntime`)**: Gates self-modification actions behind `require_hitl_for_self_modify` and git-backed rollback.

## Install and run standalone

```bash
git clone https://github.com/Mr-Nobody-Anonymous/All-in-One.git
cd All-in-One
pip install --no-deps -e .    # or ./install.sh / ./install.ps1

# Verify package and safety gates (pure Python 3.10+ stdlib)
python -m unittest discover -s tests -v

# Inspect all 23 repositories and callable tools
all-in-one catalog
all-in-one tools

# Call any repository as a tool or run the recall -> act -> crystallize loop
all-in-one invoke --tool hermes_runtime --action inspect
all-in-one run --goal "Analyze failure logs and crystallize reusable skill" --provider dry_run

# Start the stdio MCP server (23 repo tools + all_in_one_run)
all-in-one mcp
```

For low-disk machines, clone only the lightweight runtime and check out upstream trees selectively:

```bash
git clone --filter=blob:none --sparse https://github.com/Mr-Nobody-Anonymous/All-in-One.git
cd All-in-One
git sparse-checkout set src tests config scripts .github pyproject.toml README.md install.ps1 install.sh
python scripts/init_selected.py evolution_infra
```

## Included source repositories (23)

| Cloned repository | Tool name | AI plane | Source directories and modules | Role and notes |
|---|---|---|---|---|
| [ollama](https://github.com/ollama/ollama) | `ollama_server` | `plane_2_models` | `cmd`, `api`, `openai`, `server`, `llama`, `llm`, `runner`, `tools` | Local OpenAI-compatible GGUF model runner, API server, and CLI |
| [airllm](https://github.com/lyogavin/airllm) | `airllm_low_vram` | `plane_2_models` | `air_llm`, `examples`, `eval`, `training`, `rlhf` | Layer-wise and MoE per-expert streaming inference in 4-12 GB VRAM |
| [kimi-k3-in-c](https://github.com/FareedKhan-dev/kimi-k3-in-c.git) | `kimi_k3_cpu_engine` | `plane_2_models` | `src`, `include`, `benchmarks`, `examples`, `tools` | Portable C99 CPU-only inference engine for 2.78T Kimi K3 in ~8 GB RAM |
| [gpt4free](https://github.com/xtekky/gpt4free) | `g4f_proxy` | `plane_2_models` | `g4f`, `g4f-go`, `g4f_cli.py`, `models`, `etc` | Multi-provider unofficial LLM/media aggregator (g4f, g4f-go, g4f_cli.py) (Unofficial providers; disabled unless allow_unofficial_providers=True.) |
| [hermes-agent](https://github.com/NousResearch/hermes-agent) | `hermes_runtime` | `plane_4_orchestration` | `agent`, `hermes_cli`, `gateway`, `tools`, `skills`, `cron`, `providers`, `plugins` | Persistent CLI/gateway agent with subagents, cron, FTS5 recall, RPC tools, and skill learning |
| [OpenHands](https://github.com/OpenHands/OpenHands) | `openhands_canvas` | `plane_3_runtime_embodied` | `src`, `electron`, `docker`, `helm`, `specs`, `tools` | Self-hosted Agent Canvas control center and ACP container/remote backends |
| [agent-zero](https://github.com/agent0ai/agent-zero) | `agent_zero_os` | `plane_3_runtime_embodied` | `agent.py`, `initialize.py`, `agents`, `api`, `tools`, `skills`, `plugins`, `webui`, `docker` | Dockerized Linux desktop agent with browser DOM annotation, cowork, plugins, and skills |
| [aider](https://github.com/Aider-AI/aider) | `aider_coder` | `plane_3_runtime_embodied` | `aider`, `benchmark`, `scripts`, `tests` | Git-aware terminal AI pair programmer with repo-map and diff editing |
| [ouroboros](https://github.com/razzant/ouroboros) | `ouroboros_constitution` | `plane_4_orchestration` | `BIBLE.md`, `launcher.py`, `ouroboros`, `supervisor`, `prompts`, `skills`, `web` | Constitution-driven (BIBLE.md) persistent self-modifying agent with review gates and git continuity |
| [superpowers](https://github.com/obra/superpowers) | `superpowers_workflow` | `plane_4_orchestration` | `skills`, `hooks`, `scripts`, `AGENTS.md`, `GEMINI.md` | Composable engineering skills enforcing spec, plan, red/green TDD, and subagent review |
| [devika](https://github.com/stitionai/devika) | `devika_prototype` | `plane_3_runtime_embodied` | `devika.py`, `src`, `ui`, `benchmarks` | Experimental AI software engineer (devika.py, src/, ui/) kept as reference (Early incomplete prototype; kept for architectural reference.) |
| [SuperAGI](https://github.com/TransformerOptimus/SuperAGI) | `superagi_runner` | `plane_4_orchestration` | `main.py`, `cli2.py`, `superagi`, `gui`, `workspace`, `migrations` | Legacy Celery/Postgres/GUI autonomous agent runner (main.py, cli2.py, superagi/) (Legacy runner; superseded by hermes-agent and OpenHands.) |
| [EvoAgentX](https://github.com/EvoAgentX/EvoAgentX) | `evoagentx_workflow` | `plane_4_orchestration` | `evoagentx/workflow`, `evoagentx/agents`, `evoagentx/hitl`, `evoagentx/optimizers`, `evoagentx/tools`, `evoagentx/evaluators` | WorkFlowGenerator DAGs, HITLInterceptorAgent, built-in tools, and TextGrad/MIPRO/AFlow optimizers |
| [a-evolve](https://github.com/A-EVO-Lab/a-evolve) | `a_evolve_workspace` | `plane_5_evolution_memory` | `agent_evolve/api.py`, `agent_evolve/contract`, `agent_evolve/algorithms`, `agent_evolve/engine`, `agent_evolve/agents`, `seed_workspaces` | AgentWorkspace filesystem contract (prompts/skills/tools/memory), algorithms, and Git rollback |
| [ultron](https://github.com/modelscope/ultron) | `ultron_hub` | `plane_5_evolution_memory` | `ultron/server.py`, `ultron/services/memory`, `ultron/services/skill`, `ultron/services/harness`, `ultron/services/trajectory`, `ultron/api/sdk` | FastAPI Memory Hub, Skill Hub (clustering/crystallization), Harness Hub, and Trajectory Hub |
| [voyager](https://github.com/minedojo/voyager) | `voyager_skill_library` | `plane_5_evolution_memory` | `voyager`, `skill_library`, `installation` | Automatic curriculum, vector-indexed executable skill library, and iterative error feedback |
| [evolver](https://github.com/EvoMap/evolver) | `evolver_gep` | `plane_5_evolution_memory` | `index.js`, `cli-options.js`, `src`, `conformance`, `scripts` | Node.js GEP protocol engine encoding runtime history into Gene/Capsule assets with git stash rollback |
| [textgrad](https://github.com/zou-group/textgrad) | `textgrad_optimizer` | `plane_5_evolution_memory` | `textgrad`, `evaluation`, `examples`, `tests` | PyTorch-like autograd for textual feedback gradients optimizing prompts and chains |
| [openevolve](https://github.com/algorithmicsuperintelligence/openevolve) | `openevolve_code_search` | `plane_5_evolution_memory` | `openevolve-run.py`, `openevolve/controller.py`, `openevolve/database.py`, `openevolve/evaluator.py`, `configs` | Evolutionary coding agent (controller, database, evaluator, novelty_judge) for code/kernel discovery |
| [sia](https://github.com/hexo-ai/sia) | `sia_self_improver` | `plane_5_evolution_memory` | `sia`, `docs`, `tests` | Meta/Target/Feedback loop updating both task-agent harness code and model weights with web UI |
| [self_improving_coding_agent](https://github.com/MaximeRobeyns/self_improving_coding_agent) | `sica_self_editor` | `plane_5_evolution_memory` | `runner.py`, `base_agent`, `benchmark_data`, `sandbox`, `scripts` | Dockerized iterative coding agent (runner.py, base_agent, sandbox) evaluating and editing itself |
| [intercode](https://github.com/princeton-nlp/intercode) | `intercode_sandbox` | `plane_1_simulation` | `intercode`, `data`, `docker`, `experiments`, `run_demo.py` | Dockerized interactive Bash/SQL/Python code evaluation benchmark environment |
| [deep-neuroevolution](https://github.com/uber-research/deep-neuroevolution) | `deep_neuroevolution_trainer` | `plane_5_evolution_memory` | `es_distributed`, `gpu_implementation`, `configurations`, `visual_inspector`, `scripts` | Distributed Evolution Strategies and DeepGA for training neural RL policies |
