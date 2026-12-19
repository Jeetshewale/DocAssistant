import argparse
import hashlib
from pathlib import Path

from docassist.agent.factory import build_agent_llm
from docassist.agent.service import build_system_prompt
from docassist.agent.skills import SkillLibrary
from docassist.config import get_settings
from docassist.embeddings.factory import build_embedder
from docassist.evals.runner import load_cases, run_evals, save_report
from docassist.storage.base import Access
from docassist.storage.factory import build_store
from docassist.tools.registry import ToolContext


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the eval cases against the agent."
    )
    parser.add_argument("--label", required=True, help="name of this run, e.g. k4")
    parser.add_argument("--cases", default="evals/cases.json")
    parser.add_argument("--top-k", type=int, default=4)
    parser.add_argument(
        "--delay", type=float, default=15.0, help="seconds between questions"
    )
    parser.add_argument("--only", nargs="*", help="run only these case ids")
    args = parser.parse_args()

    settings = get_settings()
    cases = load_cases(Path(args.cases))
    if args.only:
        cases = [c for c in cases if c.id in args.only]

    skills = SkillLibrary(settings.skills_dir)
    system_prompt = build_system_prompt(skills)  # same as cli.py and the API
    store = build_store(settings)
    try:
        ctx = ToolContext(
            store=store,
            embedder=build_embedder(settings),
            top_k=args.top_k,
            skills=skills,
            access=Access.shared_only(),  # what a normal user can see
        )
        llm = build_agent_llm(settings, skills)
        results = run_evals(cases, llm, ctx, delay=args.delay)
    finally:
        store.close()

    model = (
        settings.gemini_model
        if settings.llm_backend == "gemini"
        else settings.compat_model
    )
    config = {
        "label": args.label,
        "llm_backend": settings.llm_backend,
        "model": model,
        "top_k": args.top_k,
        "prompt_id": hashlib.sha256(system_prompt.encode()).hexdigest()[:8],
    }
    report = save_report(Path("evals/results") / f"{args.label}.json", config, results)
    print("\nSummary:", report["summary"])


if __name__ == "__main__":
    main()
