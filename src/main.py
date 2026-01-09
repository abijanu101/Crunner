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
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL")
MINGW32_MAKE_PATH = os.getenv("MINGW32_MAKE_PATH")

if not OPENROUTER_KEY or not MINGW32_MAKE_PATH or not OPENROUTER_MODEL:
    raise RuntimeError(".env information is missing")


class Agent:
    """A C++ Code Generating Agent"""

    def __init__(self):
        """Read from system_prompt.txt and system_tools.json to get the Agent Ready"""
        with open(CONFIG_PATH / "system_prompt.txt") as sysPrompt:
            buffer = sysPrompt.read()
            self.messages: list[dict[str, str | object | list]] = [
                {"role": "system", "content": buffer}
            ]

        with open(CONFIG_PATH / "system_tools.json") as sysTools:
            buffer = sysTools.read()
            self.tools = json.loads(buffer)

    def chat(self, text:str) -> str:
        """Process user input"""
        
        self.messages.append({"role": "user", "content": text})
        return self._chat_helper()

    def _chat_helper(self) -> str:
        """Generate Stuff"""
        
        # Send LLM message
        response = self._prompt()
        if response.status_code != 200:
            print(response.text)
        message = json.loads(response.text)["choices"][0]["message"]
        pprint.pprint(message)

        self.messages.append(
            {
                "role": "assistant",
                "content": message["content"],
                "tool_calls": message.get("tool_calls", None)
            }
        )

        # Process tool calls if any
        for tool_call in message.get("tool_calls", []):
            function_name = tool_call["function"]["name"]
            if tool_call["function"]["arguments"]:
                function_args = json.loads(tool_call["function"]["arguments"])
            else: 
                function_args = None
            tool_call_id = tool_call["id"]

            function_result = self.handle_tool_call(function_name, function_args)
            print("Result:" , function_result)
            self.messages.append({
                "role": "tool",
                "tool_call_id": tool_call_id,
                "name": function_name,
                "content": function_result
            })

        if message["tool_calls"]:
            self._chat_helper()
            return "L"

        pprint.pprint(message["tool_calls"])
        return "W"

        
    def _prompt(self) -> requests.Response:
        """Prompt an LLM with the current history of messages"""
        
        return requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {OPENROUTER_KEY}"},
            data=json.dumps(
                {
                    "model": OPENROUTER_MODEL,
                    "messages": self.messages,
                    "tools": self.tools,
                    "tool_choice": "auto",
                }
            ),
        )

    def handle_tool_call(self, function_name, function_args):
        """Handle tool call"""

        if function_name == "write_to_file":
            return self.write_to_file(function_args["file_path"], function_args["content"])
        if function_name == "compile":
            return self.compile()
        if function_name == "execute":
            return self.execute(function_args["args"] if function_args else [])
        return "Unrecognized tool call"


    def write_to_file(self, file_path: str, content: str) -> str:
        """Save input string to a file in the sandbox (paths must all be relative to the sandbox root with no usage of '../' allowed"""

        if "../" in file_path:
            return "Invalid file path entered"

        full_path = SANDBOX_PATH / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        with open(full_path, "w") as file:
            file.write(content)
        return "Saved to file successfully"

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

    def compile(self) -> str:
        """Runs 'makefile' in a subshell"""
        return self._run_subprocess([str(MINGW32_MAKE_PATH)])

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


if __name__ == "__main__":
    a = Agent()
    a.chat("Write a very minimal bubble sort implementation for [1, 0, 5, 2, 4] in C")
