import json
from typing import Any

def parse_json(value: Any) -> Any:
    return json.loads(value) if isinstance(value, str) else value
