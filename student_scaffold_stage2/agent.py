from __future__ import annotations

from typing import Any

from course_project.json_tools import (
    exhausted_invalid_feedback,
    invalid_json_feedback,
    parse_action,
)
from course_project.student_api import SessionResult, StudentAgent, StudentRuntime

from .common import (
    assistant_message,
    build_system_prompt,
    choose_preferred_slot,
    extract_direct_time_preference,
    latest_time_window,
    tool_result_message,
)


class MemoryStudentAgent(StudentAgent):
    def __init__(self, settings: Any) -> None:
        self.settings = settings

    def run_session(self, session, runtime: StudentRuntime) -> SessionResult:  # noqa: ANN001
        """Stage-2 agent: your Stage-1 loop extended with persistent memory.

        Copy your Stage-1 run_session here, then add three pieces using the
        patterns from the mini-stages:

        BEFORE the tool loop:
          1. Detect a time preference in the user message; write it to memory
             if one is found.                                           (mini_1)
          2. Search memory for any stored preference for this user.
             Save the result — you'll use it at the create_event step.  (mini_2)

        INSIDE the tool loop:
          3. Each time find_free_slots returns, save the slot list. When the
             model then requests create_event, intercept the arguments and
             override start_time with the preferred slot if one exists.
             (mini_3 + mini_4)

        Edge cases to handle: what if create_event is requested before
        find_free_slots has run? What hint, if any, do you add to the system
        prompt when active_preference is set, and how do you word it?

        Do not hard-code users, note titles, dates, attendees, or expected slots.
        Hidden sessions use different values.
        """
        messages: list[dict[str, Any]] = [{"role": "user", "content": session.user_message}]
        preference = extract_direct_time_preference(session.user_message)
        if preference is not None:
            runtime.write_memory(
                key="preferred_time_window",
                value=preference,
                evidence=session.user_message,
                confidence=1.0,
            )
        memories = runtime.search_memory(key="preferred_time_window")
        active_preference = latest_time_window(memories)
        last_available_slots = None

        invalid_response_count = 0
        final_response = ""

        for turn_index in range(runtime.max_model_turns):
            system_prompt = build_system_prompt(runtime)

            response = runtime.complete(
                messages=[{"role": "system", "content": system_prompt}] + messages,
                require_json=True,
            )
            try:
                messages.append(assistant_message(response=response))
                action = parse_action(response.content)
            except:
                invalid_response_count = invalid_response_count + 1
                messages.append({"role": "user", "content": invalid_json_feedback()})
                continue


            tool_call = action.get("tool_call")
            if tool_call:
                tool_name = tool_call["name"]
                arguments = tool_call.get("arguments", {})

                if tool_name == "calendar.create_event":
                    if last_available_slots and active_preference:
                        preferred_slot = choose_preferred_slot(
                            last_available_slots,
                            active_preference
                        )
                        if preferred_slot:
                            arguments["start_time"] = preferred_slot

                tool_name, _, result = runtime.call_tool(
                    tool_name=tool_name,
                    arguments=arguments,
                    turn_index=turn_index,
                )

                if tool_name == "calendar.find_free_slots" and isinstance(result, dict):
                    slots = result.get("available_slots", [])
                    last_available_slots = [str(s) for s in slots if isinstance(s, str)]

                messages.append(tool_result_message(tool_name, result))
                continue
            final_response = action.get("final_response", "").strip()
            if final_response:
                final_response = action["final_response"]
                break

        # Return the result to the benchmark.
        if not final_response and invalid_response_count > 0:
            final_response = exhausted_invalid_feedback()
        return runtime.finish(final_response)

def build_agent(settings: Any) -> MemoryStudentAgent:
    return MemoryStudentAgent(settings)
