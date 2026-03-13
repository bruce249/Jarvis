"""
Jarvis — Automation Task Runner
Requests a step-by-step plan from the cloud and executes each step
using system tools.
"""
import json
import logging

from tools import system_tools

logger = logging.getLogger("jarvis.automation")

PLAN_SYSTEM_PROMPT = """\
You are an automation planner. Given a task description, produce a JSON array of steps.
Each step is an object with:
  - "action": one of "open_app", "open_file", "list_directory", "click_ui_element", "shell_command"
  - "args": a dict of arguments for the action
  - "description": a brief human-readable description of what this step does

Example:
[
  {"action": "open_app", "args": {"name": "notepad"}, "description": "Open Notepad"},
  {"action": "shell_command", "args": {"command": "echo hello"}, "description": "Print hello"}
]

Output ONLY the JSON array, no markdown fences, no explanation.
"""


def run_plan(task_description: str, nvidia_client) -> str:
    """
    Ask the cloud model for a plan, then execute each step.

    Returns a summary of what was done.
    """
    # 1. Get plan from cloud
    messages = [
        {"role": "system", "content": PLAN_SYSTEM_PROMPT},
        {"role": "user", "content": task_description},
    ]
    raw_plan = nvidia_client.chat(messages, max_tokens=1024, temperature=0.2)

    # 2. Parse JSON
    try:
        # Strip markdown fences if the model included them
        clean = raw_plan.strip()
        if clean.startswith("```"):
            clean = clean.split("\n", 1)[1]
        if clean.endswith("```"):
            clean = clean.rsplit("```", 1)[0]
        steps = json.loads(clean.strip())
    except json.JSONDecodeError as e:
        logger.error("Failed to parse automation plan: %s\nRaw: %s", e, raw_plan)
        return f"⚠️ Could not parse the automation plan:\n{raw_plan}"

    if not isinstance(steps, list):
        return f"⚠️ Unexpected plan format:\n{raw_plan}"

    # 3. Execute each step
    results = []
    for i, step in enumerate(steps):
        action = step.get("action", "")
        args = step.get("args", {})
        desc = step.get("description", action)
        logger.info("Step %d/%d: %s", i + 1, len(steps), desc)

        try:
            if action == "open_app":
                result = system_tools.open_app(args.get("name", ""))
            elif action == "open_file":
                result = system_tools.open_file(args.get("path", ""))
            elif action == "list_directory":
                result = system_tools.list_directory(args.get("path"))
            elif action == "click_ui_element":
                result = system_tools.click_ui_element(
                    int(args.get("x", 0)), int(args.get("y", 0))
                )
            elif action == "shell_command":
                import subprocess
                cmd = args.get("command", "")
                proc = subprocess.run(
                    cmd, shell=True, capture_output=True, text=True, timeout=30,
                )
                result = proc.stdout or proc.stderr or "✅ Done (no output)"
            else:
                result = f"⚠️ Unknown action: {action}"
        except Exception as e:
            result = f"⚠️ Error: {e}"

        results.append(f"**Step {i+1}**: {desc}\n{result}")

    return "\n\n".join(results)
