# All-in-One: Self-Evolving AI Runtime and Optimizer Stack

`All-in-One` (`all-in-one-ai`) bundles 23 open-source model serving, coding agent, memory, and optimization source trees alongside an installable Python coordinator. The coordinator supports source discovery, SQLite memory, optional Ollama generation, explicitly configured command execution, and evolution planning. The upstream projects remain independent and require their own setup.

Pairs with [Kratos](https://github.com/Mr-Nobody-Anonymous/Kratos) inside [kratos-all-in-one](https://github.com/Mr-Nobody-Anonymous/kratos-all-in-one), or installs and runs standalone.

## Current integration status and workbench

The bundled upstream projects remain separate source trees. The wrapper can
inspect all 23, search their source, seed local memory, send a goal and recalled
context to Ollama, and produce an evolution **plan**. It does not autonomously
orchestrate, install, train, or optimize all upstream projects. A recorded task
is an attempt, not a verified success. The diagrams below describe the intended
architecture and the capabilities of upstream projects, not a verified
end-to-end integration.

```bash
all-in-one health                        # source availability for all 23
all-in-one search "skill" --tool superpowers_workflow --limit 5
# Explicit opt-in to run a command in an upstream project's directory:
all-in-one exec --tool superpowers_workflow --approved -- python --version

# Requires Docker and an already downloaded, trusted image:
all-in-one sandbox --tool superpowers_workflow --image python:3.12 --approved -- python --version
all-in-one compare --baseline superpowers_workflow --candidate voyager_skill_library \
  --image python:3.12 --approved -- python --version
```

`exec` runs the exact argv you supply **on your host**, not in a sandbox. Only
run commands and projects you trust; they can read or change files, access the
network, spawn processes, or incur costs. The approval flag is consent, not a
security boundary. A timeout stops the direct process, but descendants may
survive. Output is truncated in the response; temporary output files can grow
while a command runs. The disabled-by-default unofficial provider policy also
applies. The individual projects still need their own dependencies and setup;
entrypoint hints are informational, not verified commands. Execution is not
exposed through MCP.

### Read-only dashboard

```bash
all-in-one dashboard
```

Open the address printed by the command in your local browser. The dashboard
shows project source availability, categories, a filter, and basic diagnostics.
It does not run agents, show private history, or provide approvals. Source
presence is not proof of runtime readiness. It binds to loopback by default;
there is **no authentication**, so binding to another interface requires
`--allow-remote` and exposes the dashboard's project and environment metadata
to anyone who can reach it. Do not expose it to an untrusted network.

### Coordinated workflows

`workflow` coordinates discovery, memory recall, sequential project jobs,
model synthesis, and an evolution plan in one JSON report. The sample is
[`examples/coordinated-workflow.json`](examples/coordinated-workflow.json):

```bash
# Check prerequisites without contacting the network (optional: --probe-ollama).
all-in-one doctor

# Validate and fingerprint a workflow without executing or writing memory.
all-in-one workflow examples/coordinated-workflow.json --check

# Plan jobs without running them (still seeds and writes local SQLite memory).
all-in-one workflow examples/coordinated-workflow.json

# Run every job in the file, using an already available Docker image.
all-in-one workflow examples/coordinated-workflow.json --execute --approved
```

Jobs specify a catalog tool name, local Docker image, argument array, and phase
(`execute` or `evaluate`). Execution jobs must precede evaluation jobs. Each
runs in its own offline container; a failure skips subsequent jobs. Output from
completed jobs and recalled memory is supplied as **untrusted context** to the
configured model for synthesis. `dry_run` is simulated; set `provider` to
`ollama` and configure a running server for a model response. The evolution
phase is a plan, not an optimizer run. Status `completed` means the configured
steps finished, not that the user's goal was achieved; evaluation is based only
on the exit code of tests you choose.

For an extra review check, pass the SHA-256 printed by `--check` as
`--approval-digest DIGEST` alongside `--execute --approved`. A mismatch stops
the run before memory writes or jobs. The digest covers the normalized workflow
definition, not the project source contents or Docker image, and is not an
authentication mechanism. Pin and review images separately.

Review the entire workflow before approving it: the approval covers every job.
No model-generated command is executed automatically. Containers do not share
writable artifacts, so multi-step projects requiring shared workspaces, network,
credentials, or GPU access need their own integration. The coordinator makes
all enabled project trees available through this common interface; it does not
install or implement bespoke integrations for each upstream project.

### Review and test a patch

The patch commands operate on a **user-supplied** unified Git diff relative to
one catalog project's directory. They do not generate changes or run an agent.

```bash
# Review the actual diff file first, then check applicability and get its SHA-256.
all-in-one patch --tool superpowers_workflow --file change.patch

# Optional: apply it to a temporary project copy and run a test in offline Docker.
# This requires an already downloaded trusted image and explicit consent.
all-in-one patch-test --tool superpowers_workflow --file change.patch \
  --image python:3.12 --approved -- python -m unittest discover

# After reviewing the diff and test results, apply to the original project.
all-in-one patch --tool superpowers_workflow --file change.patch \
  --apply --approved --digest YOUR_REVIEWED_SHA256

# Check and, after review, explicitly reverse the same patch if it still applies.
all-in-one patch --tool superpowers_workflow --file change.patch --reverse
all-in-one patch --tool superpowers_workflow --file change.patch \
  --reverse --apply --approved --digest YOUR_REVIEWED_SHA256

# View recent recorded tasks or search local memory.
all-in-one history --limit 10
all-in-one recall "debugging"
```

Applying changes requires the exact patch digest and a fresh `git apply --check`;
it does not require or verify a prior test. The digest protects against changes
to the patch file, not against changes to the source, image, or test environment.
`patch-test` copies the current source into a temporary directory (excluding
common dependency directories), patches that copy, and runs the chosen command
with the same restrictions as `sandbox`. It may require substantial disk space;
the selected image and command determine the test's validity. Source changes
between test and apply are not tracked. A passing exit code isn't proof of
quality or safety. The test may need dependencies unavailable in an offline,
read-only container. Save or commit your own changes before applying; there is
no automatic backup, trusted approval store, or patch provenance verification.
Reverse application is manual and only works when the inverse patch still applies;
it is not a substitute for a backup. Docker is unavailable in some environments and its isolation has
limits described below.

History contains only the summaries currently recorded in SQLite, not a full
or tamper-proof audit log. Both history and memory can contain sensitive data.

### Docker evaluation limitations

The sandbox requires Docker and a locally available image (no automatic pull).
It mounts the selected source read-only, disables networking and Linux
capabilities, runs as a non-root UID, limits CPU, memory and process count, and
uses a read-only container filesystem with a small temporary directory. Commands
that require writes in the project tree, network access, a GPU, credentials, or
additional dependencies may not work. `compare` checks command exit codes only:
select a real test or benchmark, not merely `python --version`. No files are
promoted or changed by the comparison.

Docker is not a complete security boundary. Use only trusted images and code;
source files mounted into the container are readable, including any secrets in
that tree. The Docker daemon and host must be configured securely. Captured output
uses temporary host files that may grow during a run, and container cleanup can
fail if the daemon is unavailable. Check the reported container name in that
case. These commands are CLI-only and require explicit approval.

### Implementation phases

- **Discovery:** `catalog`, `tools`, `health`, `invoke`, and source `search`
  cover the 23 source trees. Health checks files, not installed dependencies.
- **Model and memory:** `bootstrap` and `run` provide SQLite recall and Ollama
  generation. Recalled material is untrusted and model output requires review.
- **Execution:** `exec` lets a user explicitly launch a command in any enabled
  project. This generic bridge is not a project-specific integration or sandbox.
- **Evaluation:** `sandbox` runs a user-specified command in an offline Docker
  container. `compare` runs the same command against two project trees and
  reports exit codes and output; it does not measure quality automatically or
  promote a candidate. Choose a meaningful test that both trees support.
- **Evolution:** `evolve` selects assets and describes a plan; it does not run an
  optimizer, even with `--execute`. The flag only changes the approval check.
  Automatic optimization, project-specific adapters, comprehensive benchmarking,
  stronger approval workflows, and promotion/rollback remain future work.


## Intended architecture (not fully integrated)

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

The diagram describes the intended roles of the included upstream projects,
not capabilities that the coordinator automatically runs. Model serving,
execution environments, memory systems, optimization, and safety features
must each be configured and verified separately. The wrapper's evolution
command produces a plan; it does not train weights, perform optimization, or
provide automatic rollback.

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

# Inspect a repository or run the basic memory and generation loop
all-in-one invoke --tool hermes_runtime --action inspect
all-in-one run --goal "Analyze failure logs and crystallize reusable skill" --provider dry_run

# Start the stdio MCP server (repository inspection and wrapper tools)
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

## Research and references

The coordinator's diagnostics and sandbox documentation were informed by:

- [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility):
  Ollama supports a subset of the OpenAI API, including chat completions.
- [Docker Engine security](https://docs.docker.com/engine/security/): container
  isolation depends on the host, daemon, and configuration.
- [Docker bind mounts](https://docs.docker.com/engine/storage/bind-mounts/):
  bind mounts are tied to the daemon host; read-only mounts prevent writes to
  the mounted tree but do not hide its contents.

These references are not an assurance that every included project or sandbox
configuration has been tested on your system.
