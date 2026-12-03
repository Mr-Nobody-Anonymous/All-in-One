"""Catalog of all 23 All-in-One inference, runtime, memory, and self-evolution repositories."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class AllInOneRepo:
    name: str
    tool_name: str
    layer: Literal["inference", "agent_runtime", "coding_agent", "workflow_evolution", "evolution_infra", "collective_intelligence", "skill_library", "code_evolution", "hybrid_evolution", "prompt_optimization", "eval_sandbox", "rl_evolution", "self_modifying_agent", "workflow_skills", "inference_unofficial"]
    upstream_url: str
    source_modules: tuple[str, ...]
    entrypoint_hint: str
    footprint: Literal["tiny", "light", "medium"]
    hitl_gated: bool = False
    caveat: str = ""


ALL_IN_ONE_REPOS: tuple[AllInOneRepo, ...] = (
    AllInOneRepo("ollama", "ollama_server", "inference", "https://github.com/ollama/ollama", ("cmd", "api", "openai", "server", "llama", "llm", "runner", "tools"), "ollama serve", "medium"),
    AllInOneRepo("airllm", "airllm_low_vram", "inference", "https://github.com/lyogavin/airllm", ("air_llm", "examples", "eval", "training", "rlhf"), "python examples/run_airllm.py", "medium"),
    AllInOneRepo("kimi-k3-in-c", "kimi_k3_cpu_engine", "inference", "https://github.com/FareedKhan-dev/kimi-k3-in-c.git", ("src", "include", "benchmarks", "examples", "tools"), "make && ./bin/k3", "medium"),
    AllInOneRepo("gpt4free", "g4f_proxy", "inference_unofficial", "https://github.com/xtekky/gpt4free", ("g4f", "g4f-go", "g4f_cli.py", "models", "etc"), "python g4f_cli.py", "light", caveat="Unofficial providers; disabled by default."),
    AllInOneRepo("hermes-agent", "hermes_runtime", "agent_runtime", "https://github.com/NousResearch/hermes-agent", ("agent", "hermes_cli", "gateway", "tools", "skills", "cron", "providers", "plugins"), "python -m hermes_cli", "light"),
    AllInOneRepo("OpenHands", "openhands_canvas", "agent_runtime", "https://github.com/OpenHands/OpenHands", ("src", "electron", "docker", "helm", "specs", "tools"), "npm run start", "medium"),
    AllInOneRepo("agent-zero", "agent_zero_os", "agent_runtime", "https://github.com/agent0ai/agent-zero", ("agent.py", "initialize.py", "agents", "api", "tools", "skills", "plugins", "webui", "docker"), "python agent.py", "medium"),
    AllInOneRepo("aider", "aider_coder", "coding_agent", "https://github.com/Aider-AI/aider", ("aider", "benchmark", "scripts", "tests"), "python -m aider", "light", hitl_gated=True),
    AllInOneRepo("ouroboros", "ouroboros_constitution", "self_modifying_agent", "https://github.com/razzant/ouroboros", ("BIBLE.md", "launcher.py", "ouroboros", "supervisor", "prompts", "skills", "web"), "python launcher.py", "light", hitl_gated=True),
    AllInOneRepo("superpowers", "superpowers_workflow", "workflow_skills", "https://github.com/obra/superpowers", ("skills", "hooks", "scripts", "AGENTS.md", "GEMINI.md"), "read skills/", "tiny"),
    AllInOneRepo("devika", "devika_prototype", "coding_agent", "https://github.com/stitionai/devika", ("devika.py", "src", "ui", "benchmarks"), "python devika.py", "light", caveat="Experimental prototype kept as reference."),
    AllInOneRepo("SuperAGI", "superagi_runner", "agent_runtime", "https://github.com/TransformerOptimus/SuperAGI", ("main.py", "cli2.py", "superagi", "gui", "workspace", "migrations"), "python cli2.py", "medium", caveat="Legacy Celery/Postgres stack."),
    AllInOneRepo("EvoAgentX", "evoagentx_workflow", "workflow_evolution", "https://github.com/EvoAgentX/EvoAgentX", ("evoagentx/workflow", "evoagentx/agents", "evoagentx/hitl", "evoagentx/optimizers", "evoagentx/tools", "evoagentx/evaluators"), "python examples/workflow_demo.py", "medium"),
    AllInOneRepo("a-evolve", "a_evolve_workspace", "evolution_infra", "https://github.com/A-EVO-Lab/a-evolve", ("agent_evolve/api.py", "agent_evolve/contract", "agent_evolve/algorithms", "agent_evolve/engine", "agent_evolve/agents", "seed_workspaces"), "python -c 'import agent_evolve as ae'", "light", hitl_gated=True),
    AllInOneRepo("ultron", "ultron_hub", "collective_intelligence", "https://github.com/modelscope/ultron", ("ultron/server.py", "ultron/services/memory", "ultron/services/skill", "ultron/services/harness", "ultron/services/trajectory", "ultron/api/sdk"), "python -m ultron.cli", "medium"),
    AllInOneRepo("voyager", "voyager_skill_library", "skill_library", "https://github.com/minedojo/voyager", ("voyager", "skill_library", "installation"), "python -c 'from voyager import Voyager'", "light"),
    AllInOneRepo("evolver", "evolver_gep", "evolution_infra", "https://github.com/EvoMap/evolver", ("index.js", "cli-options.js", "src", "conformance", "scripts"), "node index.js", "light", hitl_gated=True),
    AllInOneRepo("textgrad", "textgrad_optimizer", "prompt_optimization", "https://github.com/zou-group/textgrad", ("textgrad", "evaluation", "examples", "tests"), "python -c 'import textgrad as tg'", "light"),
    AllInOneRepo("openevolve", "openevolve_code_search", "code_evolution", "https://github.com/algorithmicsuperintelligence/openevolve", ("openevolve-run.py", "openevolve/controller.py", "openevolve/database.py", "openevolve/evaluator.py", "configs"), "python openevolve-run.py <program> <evaluator>", "light", hitl_gated=True),
    AllInOneRepo("sia", "sia_self_improver", "hybrid_evolution", "https://github.com/hexo-ai/sia", ("sia", "docs", "tests"), "sia run --task gpqa --max_gen 5 --sandbox docker", "medium", hitl_gated=True),
    AllInOneRepo("self_improving_coding_agent", "sica_self_editor", "code_evolution", "https://github.com/MaximeRobeyns/self_improving_coding_agent", ("runner.py", "base_agent", "benchmark_data", "sandbox", "scripts"), "python runner.py --iterations 5", "medium", hitl_gated=True),
    AllInOneRepo("intercode", "intercode_sandbox", "eval_sandbox", "https://github.com/princeton-nlp/intercode", ("intercode", "data", "docker", "experiments", "run_demo.py"), "python run_demo.py", "medium"),
    AllInOneRepo("deep-neuroevolution", "deep_neuroevolution_trainer", "rl_evolution", "https://github.com/uber-research/deep-neuroevolution", ("es_distributed", "gpu_implementation", "configurations", "visual_inspector", "scripts"), "python -m es_distributed.main", "medium", hitl_gated=True),
)


def by_tool() -> dict[str, AllInOneRepo]:
    return {r.tool_name: r for r in ALL_IN_ONE_REPOS}
