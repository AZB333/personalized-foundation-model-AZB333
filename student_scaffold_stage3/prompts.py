from __future__ import annotations


EXTRA_RULES = [
    "When learned memory gives a preferred time window, use it only to choose among valid free slots.",
    "Do not invent a preference if the learned extractor did not store one.",
    "Use tools to inspect the referenced note or email thread before scheduling.",
    "Use tool results rather than guessing missing scheduling fields.",
    "final_response must be a plain English sentence, never return a JSON object as your final response."
    "All required calendar fields must come from tool results. Never guess or invent missing information."
    "If the user mentions a note, use the SimpleNote tools. If the user mentions an email or thread, use the Gmail tools.",
    "If any required scheduling field is missing after reading the note or thread, search for additional information rather than guessing.",
    "If an email thread or note ID is not explicitly provided, you MUST use a search tool to find the correct ID before calling any retrieval tool."
    "A task is not complete until this tool has been successfully called."
    "Ensure the meeting has been scheduled before saying the task is complete."
    "Do not make up an email thread or note ID. If the user does not provide one, search for it using the search tools."
    "Ensure to provide meeting details in final_repsonse, such as the meeting title, date, time, duration, and attendees."
    "Always use the preferred time window from memory to choose among available slots, but only after you have the available slots from calendar.find_free_slots.",
    "You MUST read the note or email before calling calendar.find_free_slots or calendar.create_event.",
    "Call exactly one tool per response. Never call multiple tools in the same response.",
]
