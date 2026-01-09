import pathlib
import os
import dotenv
import json
import subprocess
import requests
import pprint

PROJ_ROOT = pathlib.Path(__file__).parent.parent
SANDBOX_PATH = PROJ_ROOT / "sandbox"
CONFIG_PATH = PROJ_ROOT / "config"
TMP_PATH = PROJ_ROOT / "tmp"

PIPE_PATH = TMP_PATH / "_stdout+stderr.pipe"

dotenv.load_dotenv()
OPENROUTER_KEY = os.getenv("OPENROUTER_KEY")
MINGW32_MAKE_PATH = os.getenv("MINGW32_MAKE_PATH")

if not OPENROUTER_KEY or not MINGW32_MAKE_PATH:
    raise RuntimeError(".env information is missing")

class Agent:
    """A C++ Code Generating Agent"""

    def __init__(self):
        """Read from system_prompt.txt and system_tools.json to get the Agent Ready"""
        with open(CONFIG_PATH / "system_prompt.txt") as sysPrompt:
            buffer = sysPrompt.read()
            self.messages = [{"role": "system", "content": buffer}]

        with open(CONFIG_PATH / "system_tools.json") as sysTools:
            buffer = sysTools.read()
            self.tools = json.loads(buffer)

    def prompt(self, text: str) -> str:
        """Prompt the agent to generate some code"""

        self.messages += [{"role": "user", "content": text}]
        
        
        
        return "yee haw"

    def _run_subprocess(self, args: list[str]) -> str:
        """Run a CLI command in a subshell and log stdout and stderr"""

        complete: subprocess.CompletedProcess
        with open(PIPE_PATH, "w") as pipe:
            complete = subprocess.run(
                args=args, cwd=str(SANDBOX_PATH), stdout=pipe, stderr=pipe
            )

        result = {"returnCode": str(complete.returncode)}

        with open(PIPE_PATH, "r") as pipe:
            result["cliOutput"] = pipe.read()

        return json.dumps(result)

    def execute(self, args: list[str] = []) -> str:
        """Run the compiled code in a subshell"""
        if not os.path.exists(SANDBOX_PATH / "a.exe"):
            return json.dumps(
                {
                    "returnCode": "-",
                    "cliOutput": "a.exe does not exist, could not execute",
                }
            )
        return self._run_subprocess([str(SANDBOX_PATH / "a.exe")] + args)

    def compile(self) -> str:
        """Runs 'makefile' in a subshell"""
        return self._run_subprocess([str(MINGW32_MAKE_PATH)])

    def save_to_file(self, file_path: str, payload: str) -> str:
        """Save input string to a file in the sandbox (paths must all be relative to the sandbox root with no usage of '../' allowed"""

        if "../" in file_path:
            return "Invalid file path entered"

        full_path = SANDBOX_PATH / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        with open(full_path, "w") as file:
            file.write(payload)
        return "Saved to file successfully"

if __name__ == "__main__":
    a = Agent()
    a.save_to_file("stuff/test.c", a.compile())
    pprint.pprint(a.execute())
