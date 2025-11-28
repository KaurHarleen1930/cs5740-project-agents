# Agent CLI - Educational Command-Line Agent

An educational command-line agent demonstrating the ReAct (Reasoning + Acting) pattern. Built for teaching agent architecture in courses.

## Quick Start

### 1. Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Setup

```bash
cd agent-cli
uv sync
cp .env.example .env
```

### 3. Run

```bash
uv run python agent-cli.py persona.txt
```

## What It Does

- **Conversational AI**: Chat with an AI agent that can take actions
- **File Operations**: Read, write, list, and search files (safely sandboxed)
- **Multi-line Input**: Paste large blocks of text easily
- **Real-time Status**: See what the agent is doing with colored indicators

## Basic Usage

1. Type your message (can be multiple lines)
2. Press Enter on an empty line to submit
3. Watch the agent work (status indicators show progress)
4. Type `exit` or `quit` to end

## Example Interactions

**Simple Chat:**
```
You: What can you help me with?
Agent: I can help with file operations...
```

**File Operations:**
```
You: Create a file called notes.txt with "Meeting at 3pm"

[STATUS:TOOL] Executing tool: write_file
[TOOL:write_file] Successfully wrote 15 characters to notes.txt

Agent: I've created notes.txt with your meeting reminder.
```

**List Files:**
```
You: What files are here?

[STATUS:TOOL] Executing tool: list_files
[TOOL:list_files]
Files in .:
  - notes.txt
  - persona.txt
  - agent-cli.py
```

## Status Indicators

Watch for colored status messages:

- 🔵 `[STATUS:USER]` - Prompting for input
- 🟣 `[STATUS:LLM]` - Calling the AI model
- 🟡 `[STATUS:TOOL]` - Running a tool
- 🟢 `[STATUS:SUCCESS]` - Operation successful
- 🔴 `[STATUS:ERROR]` - Something went wrong

## Available Tools

The agent can use these tools:

- **read_file**: Read a file's contents
- **write_file**: Create or overwrite a file
- **list_files**: List files in a directory
- **search_files**: Search for text in files

## Safety Features

✅ All file operations are sandboxed to the current directory
✅ Can't access parent directories or system files  
✅ Errors are handled gracefully
✅ Everything is logged to `stdout.log`

## Tips

- **Multi-line input**: Keep typing, press Enter twice when done
- **Large files**: The agent can read and write large files
- **Context memory**: The agent remembers the conversation
- **Exit anytime**: Type `exit` or press Ctrl+C

## Troubleshooting

**"Persona file not found"**
→ Make sure you're in the agent-cli directory

**"OPENAI_API_KEY not set"**
→ Copy .env.example to .env

**Tool not working?**
→ Check you're using relative paths only (no `../`)

## Learn More

For technical details, architecture, and development guide, see [DETAILS.md](DETAILS.md).

## Educational Purpose

This agent demonstrates:
- **ReAct Pattern**: How agents reason and act
- **Tool Calling**: Integration with LLM APIs
- **Context Management**: Maintaining conversation state
- **Security**: Safe file operations

Perfect for learning how AI agents work!
