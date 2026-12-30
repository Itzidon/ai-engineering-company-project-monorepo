from datetime import UTC, datetime
from hashlib import sha256


def summary(data):
    result = {}
    for key, value in data.items():
        if key in ("trace", "report", "path"):
            continue
        if key in ("md", "draft", "extracts"):
            result[key] = {
                "length": len(value),
                "sha256": sha256(str(value).encode()).hexdigest()
            }
        elif key == "sections":
            result[key] = [
                item["department_id"] for item in value
            ]
        elif key == "ctx":
            result[key] = value["department"]
        elif key == "handoff":
            result[key] = value["ticket_id"]
        elif key == "jobs":
            result[key] = list(value)
        elif key != "meta":
            result[key] = value
    return result


def traced(agent):
    def decorate(fn):
        def run(state):
            inputs = summary(state)
            output = fn(state)

            event = {
                "agent": agent,
                "input": inputs,
                "output": summary(output),
                "timestamp": datetime.now(UTC).isoformat()
            }

            return {**output, "trace": [event]}
        return run
    return decorate
