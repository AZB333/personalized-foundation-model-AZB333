- Example counts per class (morning / afternoon / none)
Counts per class: 
morning: 30, afternoon: 30, none: 30

- 2–3 examples you deliberately added and why

{"text": "I hit my stride right after waking up.", "label": "morning"}
I added this because it has a positive term with hit my stride, and has no direct morning keyword.
{"text": "I'm generally free from mid-afternoon onward.", "label": "afternoon"}
I added this because it doesn't say afternoon or noon, so the model can learn other ways to classify the afternoon.
{"text": "I am too stressed by the afternoon to have meetings.", "label": "none"}
I added this so the agent could learn more negatives.

- Your train/test split (how many examples held out, how you split)

I split the train/test 80/20 with a random shuffle. I used a fixed seed so I could reproduce results.

- Analyze one failure case by running `bash launch stage3-eval-debug': what went wrong and what you would change
  "scenario_id": "learned_memory_stage_v1",
  "users": {
    "casey": {
      "correct_sessions": 2,
      "read_sessions": 2,
      "preference_sessions": 2,
      "preference_correct_sessions": 1,
      "sessions": {
        "s1": {
          "correct_event": true,
          "read_artifact": true,
          "preferred_start": "09:00",
          "preferred_start_correct": true,
          "selected_start": "09:00",
          "score": 40
        },
        "s2": {
          "correct_event": true,
          "read_artifact": true,
          "preferred_start": "10:00",
          "preferred_start_correct": false,
          "selected_start": "16:00",
          "score": 25
        }
      },
      "memory": {
        "expected_count": 1,
        "correct_count": 1,
        "results": [
          {
            "type": "expected",
            "key": "preferred_time_window",
            "value": "morning",
            "matched": true
          }
        ],
        "stored": [
          {
            "id": "casey-m1",
            "user_id": "casey",
            "session_id": "s1",
            "key": "preferred_time_window",
            "value": "morning",
            "evidence": "Use my SimpleNote note titled 'Grant planning note' to schedule the meeting. If there is a choice, I am sharper before lunch.",
            "confidence": 0.590787185023843
          },
          {
            "id": "casey-m2",
            "user_id": "casey",
            "session_id": "s2",
            "key": "preferred_time_window",
            "value": "afternoon",
            "evidence": "Use the Gmail thread 'Equipment review' to schedule the meeting.",
            "confidence": 0.7274704935320123
          }
        ]
      },
      "event_accuracy": 1.0,
      "artifact_read_rate": 1.0,
      "preference_accuracy": 0.5,
      "memory_accuracy": 1.0,
      "total": 83.33
    },
  }

The message "Use the Gmail thread 'Equipment review' to schedule the meeting." contains no scheduling preference and is just an artifact reference. However, the classifier predicted afternoon with 0.73 confidence, which caused a wrong memory write. The agent associated Gmail thread references with afternoon because the training data contained afternoon-labeled examples with similar reference phrasing. To fix this, I would add more none labeled data that uses terms like Gmail thread or SimpleNote without the term morning or afternoon so the classifier removes that association.