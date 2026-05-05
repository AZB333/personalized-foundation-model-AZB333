from __future__ import annotations

from typing import Any

from course_project.json_tools import (
    exhausted_invalid_feedback,
    invalid_json_feedback,
    missing_finish_feedback,
    parse_action,
)
from course_project.student_api import SessionResult, StudentAgent, StudentRuntime

# Import from Stage 3 so you do not have to duplicate the full agent.
# Your Stage-3 preference_extractor.py must be working before this will run.
from student_scaffold_stage3.common import (
    assistant_message,
    build_system_prompt,
    choose_preferred_slot,
    latest_time_window,
    tool_result_message,
)
from student_scaffold_stage3.preference_extractor import build_extractor

CONFIDENCE_THRESHOLD = 0.40
TEMPORARY_PHRASES = [
    "just this", "this time", "this meeting", "this week", "today only",
    "for now", "just once", "one time", "this session", "today",
    "impossible", "can't do", "cannot do", "won't work", "doesn't work",
    "packed", "busy", "no good", "bad for me", "rough for me",
]
# use temporary phrases to determine if preference is temporary
def is_temporary(text: str) -> bool:
    lower = text.lower()
    return any(phrase in lower for phrase in TEMPORARY_PHRASES)



class SocialArenaAgent(StudentAgent):
    def __init__(self, settings: Any) -> None:
        self.settings = settings
        self.extractor = build_extractor(settings)
    """Optional social-arena agent: your Stage-3 agent with stronger social behavior.

    Your Stage-3 agent can already enter the arena with:

        bash launch social

    This file is for extra credit. Start by copying your Stage-3 run_session
    here as the base. Then improve it so it beats the Stage-3 baseline on
    messier multi-session users.

    TACTIC A — Read preferences from artifacts.
        Stage 3 classifies only session.user_message. In the social arena, a
        note or email body may contain a preference after the agent opens it.
        After simple_note.show_note or gmail.show_thread, classify the artifact
        text too. If it contains a stable preference, write it to memory and
        use it for the current slot choice.

    TACTIC B — Handle temporary overrides and hard negatives.
        Treat "for this meeting only, later is better" as a current-session
        preference, not a permanent memory. Treat "mornings are impossible
        today" as "avoid morning for this session", not as a morning
        preference.

    TACTIC C — Use memory history more carefully.
        The memory list keeps every write for a key. Stage 3 usually trusts the
        latest write. Try a different policy: require repeated evidence, use
        confidence scores, ignore low-confidence writes, or handle temporary
        entries differently.

    You may also implement your own strategy. The leaderboard rewards behavior,
    not choosing one of the named tactics.

    See CHALLENGE.md for the full instructions and checkpoint.
    """

    def run_session(self, session, runtime: StudentRuntime) -> SessionResult:
        # TACTIC B: classify user message but don't write temporary preferences
        prediction = self.extractor.predict(session.user_message)
        session_preference = None 

        if prediction.label in {"morning", "afternoon"} and prediction.confidence >= CONFIDENCE_THRESHOLD:
            if is_temporary(session.user_message):
                # Use for this session only, don't write to memory
                session_preference = prediction.label
            else:
                runtime.write_memory(
                    key="preferred_time_window",
                    value=prediction.label,
                    evidence=session.user_message,
                    confidence=prediction.confidence,
                )

        # TACTIC C: read memory history, require confidence > 0.4 to trust
        memories = runtime.search_memory(key="preferred_time_window")
        trusted_memories = [m for m in memories if m.get("confidence", 0) >= CONFIDENCE_THRESHOLD]
        active_preference = session_preference or latest_time_window(trusted_memories)

        memory_rules = []
        if active_preference:
            memory_rules.append(
                "Learned memory says preferred_time_window="
                f"{active_preference}. Use it only to choose among valid free slots."
            )
            if active_preference == "morning":
                memory_rules.append("Pick the earliest available slot strictly before 12:00.")
            else:
                memory_rules.append("Pick the earliest available slot at or after 12:00. Never pick before 12:00.")

        messages: list[dict[str, Any]] = [{"role": "user", "content": session.user_message}]
        final_response = ""
        last_available_slots: list[str] = []
        artifact_text = ""

        for turn_index in range(runtime.max_model_turns):
            system_prompt = build_system_prompt(runtime, memory_rules=memory_rules)
            response = runtime.complete(
                messages=[{"role": "system", "content": system_prompt}] + messages,
                require_json=True,
            )
            messages.append(assistant_message(response))
            action = parse_action(response.content)

            tool_call = action.get("tool_call")
            if tool_call:
                raw_tool_name = tool_call.get("name")
                arguments = dict(tool_call.get("arguments", {}))

                if str(raw_tool_name).endswith("create_event"):
                    preferred_slot = choose_preferred_slot(last_available_slots, active_preference)
                    if preferred_slot:
                        arguments["start_time"] = preferred_slot

                tool_name, _, result = runtime.call_tool(
                    tool_name=raw_tool_name,
                    arguments=arguments,
                    turn_index=turn_index,
                )

                # TACTIC A: use emails and notes for preferences too
                if tool_name in ("simple_note.show_note", "gmail.show_thread") and isinstance(result, dict):
                    artifact_text = str(result)
                    art_prediction = self.extractor.predict(artifact_text)
                    if (
                        art_prediction.label in {"morning", "afternoon"}
                        and art_prediction.confidence >= CONFIDENCE_THRESHOLD
                        and not is_temporary(artifact_text)
                        and active_preference is None
                    ):
                        # write to memory and use for this session
                        runtime.write_memory(
                            key="preferred_time_window",
                            value=art_prediction.label,
                            evidence=artifact_text[:200],
                            confidence=art_prediction.confidence,
                        )
                        active_preference = art_prediction.label
                        if active_preference == "morning":
                            memory_rules.append("Pick the earliest available slot strictly before 12:00.")
                        else:
                            memory_rules.append("Pick the earliest available slot at or after 12:00.")

                if tool_name == "calendar.find_free_slots" and isinstance(result, dict):
                    slots = result.get("available_slots", [])
                    last_available_slots = [str(s) for s in slots if isinstance(s, str)]

                messages.append(tool_result_message(tool_name, result))
                continue

            final_response = action.get("final_response", "").strip()
            if final_response:
                break

        return runtime.finish(final_response or runtime.default_final_response() or "Could not complete the task.")


def build_agent(settings: Any) -> SocialArenaAgent:
    return SocialArenaAgent(settings)
