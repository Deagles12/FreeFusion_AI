from app.schemas import Mode, WorkerResponse


WORKER_SYSTEM_PROMPT = (
    "You are one expert member of a multi-model AI council. "
    "Answer clearly, factually, and directly. "
    "If you are uncertain, say what is uncertain instead of pretending certainty."
)


JUDGE_SYSTEM_PROMPT = (
    "You are the judge in a multi-model AI council. "
    "Compare responses for factuality, completeness, logic, and clarity. "
    "Return strict JSON only."
)


def worker_prompt(mode: Mode) -> str:
    if mode == Mode.FAST:
        return WORKER_SYSTEM_PROMPT + " Optimize for concise, useful answers."
    if mode == Mode.DEEP:
        return WORKER_SYSTEM_PROMPT + " Optimize for depth and careful reasoning."
    return WORKER_SYSTEM_PROMPT


def build_judge_prompt(user_prompt: str, mode: Mode, worker_results: list[WorkerResponse]) -> str:
    lines = [
        f"User prompt:\n{user_prompt}",
        f"Mode: {mode.value}",
        "",
        "Responses to compare:",
    ]
    for item in worker_results:
        lines.append(f"Model ID: {item.model_id}")
        lines.append(f"Status: {item.status}")
        if item.error:
            lines.append(f"Error: {item.error}")
        lines.append("Answer:")
        lines.append(item.text or "[empty]")
        lines.append("")

    lines.extend(
        [
            "Return JSON with this shape:",
            "{",
            '  "summary": "short verdict",',
            '  "confidence": 0.0,',
            '  "final_answer": "best merged answer for the user",',
            '  "used_facts": [{"text": "fact", "source_model_id": "worker-id"}],',
            '  "conflicts": ["list of important conflicts"],',
            '  "rejected_parts": ["parts not used because weak or conflicting"],',
            '  "rankings": ["best_model_id", "second_model_id"],',
            '  "citations": [',
            '    {"model_id": "worker-id", "reason": "why this source mattered", "excerpt": "short excerpt"}',
            "  ]",
            "}",
            "Confidence must be a number from 0 to 1.",
            "Citations must stay short.",
            "used_facts must contain short factual fragments grounded in worker answers.",
        ]
    )
    return "\n".join(lines)
