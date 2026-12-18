import json, sys
from .tax import solve
from .intake import read_profile as parse

if __name__ == "__main__":
    year = int(sys.argv[1])
    text = " ".join(sys.argv[2:]) or input("Describe salary or paste structured JSON: ")
    x = json.loads(text) if text.startswith("{") else parse(text)
    print(json.dumps(x if "ask" in x else solve(x, year), default=str, indent=2))
