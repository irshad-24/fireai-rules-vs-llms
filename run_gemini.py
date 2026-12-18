from dotenv import load_dotenv
import os
import sys
import runpy

load_dotenv(".env", override=True)

os.environ["GEMINI_MODEL"] = "gemini-3.1-flash-lite"
os.environ["DELAY"] = "15"

if not os.getenv("GEMINI_API_KEY"):
    raise ValueError("Gemini API key missing")

print("Gemini API key loaded successfully")
print("Model:", os.environ["GEMINI_MODEL"])

sys.argv = ["run_all.py", "--live"]

runpy.run_path("run_all.py", run_name="__main__")
