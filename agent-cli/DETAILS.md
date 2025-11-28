# Agent CLI - Technical Details

Comprehensive technical documentation for the educational command-line agent client demonstrating the ReAct (Reasoning + Acting) pattern.

## Architecture

### ReAct Pattern Implementation

```
┌─────────────────────────────────────────────────────┐
│ Initialization                                      │
│  • Load persona file as system prompt              │
│  • Setup built-in file tools                       │
│  • Configure OpenAI client                         │
│  • Initialize conversation context                 │
└─────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────┐
│ Conversation Loop (until 'exit'/'quit')            │
│                                                     │
│  1. Get User Input (multi-line support)            │
│     └─> Empty line submits input                   │
│                                                     │
│  2. Add to Context: messages.append(user_msg)      │
│                                                     │
│  3. Call LLM                                        │
│     └─> Send: system + conversation + tools        │
│                                                     │
│  4. Process Response                                │
│     ├─> Tool Call?                                  │
│     │   ├─> Execute tool (built-in)               │
│     │   ├─> Add tool result to context            │
│     │   └─> Loop back to step 3 (LLM responds)    │
│     │                                              │
│     └─> Direct Response?                            │
│         ├─> Display to user                        │
│         ├─> Add to context                         │
│         └─> Loop back to step 1                    │
└─────────────────────────────────────────────────────┘
```

## Component Breakdown

### 1. agent-cli.py - Main Agent Loop

**Key Functions:**

- `setup_logging()`: Configures logging to both file and console
- `status_message(message, type)`: Displays colored status indicators
- `get_multiline_input()`: Handles multi-line user input
- `load_persona(file)`: Loads and validates persona file
- `execute_tool(name, args)`: Executes built-in tools safely
- `agent_loop(persona_file)`: Main conversation loop

**Status Indicators:**
- `[STATUS:INFO]` (cyan) - General information
- `[STATUS:USER]` (blue) - User input prompts
- `[STATUS:LLM]` (magenta) - LLM API activity
- `[STATUS:TOOL]` (yellow) - Tool execution
- `[STATUS:SUCCESS]` (green) - Successful operations
- `[STATUS:ERROR]` (red) - Errors

**Tool Call Flow:**
1. LLM returns tool_calls in response
2. Add assistant message with tool_calls to context
3. Execute each tool, capture results
4. Add tool results to context with tool_call_id
5. Call LLM again with updated context
6. Display final response

### 2. tools.py - Built-in File Operations

**Security Layer:**
```python
def validate_path(path_str: str) -> Path:
    """Ensure path is within current working directory"""
    resolved = Path(path_str).resolve()
    cwd = Path.cwd()
    if not str(resolved).startswith(str(cwd)):
        raise SecurityError("Path outside working directory")
    return resolved
```

**Tool Functions:**

1. **read_file(file_path: str) -> str**
   - Validates path within cwd
   - Reads as UTF-8 text
   - Handles binary files gracefully
   - Returns error messages for issues

2. **write_file(file_path: str, content: str) -> str**
   - Validates path within cwd
   - Creates parent directories if needed
   - Writes UTF-8 text
   - Returns success/error message

3. **list_files(directory_path: str = ".", recursive: bool = False) -> str**
   - Validates directory path
   - Lists files and directories
   - Optional recursive traversal
   - Returns formatted list

4. **search_files(directory_path: str, pattern: str, case_sensitive: bool = False) -> str**
   - Validates directory path
   - Compiles regex pattern
   - Searches all text files recursively
   - Returns matches with line numbers and context

**Tool Schemas:**
- Defined in `TOOL_SCHEMAS` list
- OpenAI function calling format
- Includes descriptions and parameter schemas
- Used in LLM API calls

**Tool Dispatch:**
- `TOOL_FUNCTIONS` dict maps names to functions
- Safe execution without `globals()`
- Type-safe parameter passing

### 3. Logging System

**Configuration:**
```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('stdout.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
```

**What Gets Logged:**
- All status messages
- User input
- LLM API calls and responses
- Tool executions and results
- Errors with stack traces

**Log File:** `stdout.log` in current directory

### 4. Context Management

**Message Structure:**
```python
messages = [
    {"role": "system", "content": persona_content},
    {"role": "user", "content": user_input},
    {"role": "assistant", "content": response, "tool_calls": [...]},
    {"role": "tool", "tool_call_id": id, "content": result},
    ...
]
```

**Context Lifecycle:**
1. Initialize with system message (persona)
2. Append user messages as they come
3. Append assistant responses (with/without tool calls)
4. Append tool results when tools are called
5. Send full context to LLM each request

**No Context Pruning:**
- Simple implementation for educational purposes
- Context grows indefinitely during session
- Will hit token limits on very long conversations
- Future enhancement: implement token counting and pruning

## Configuration

### Environment Variables (.env)

```ini
# Required
OPENAI_API_KEY=<your-api-key>

# Optional (defaults provided)
OPENAI_BASE_URL=http://aitools.cs.vt.edu:7860/v1/opensource
OPENAI_MODEL=open-gpt-oss-120b
```

### Persona File Format

**Example (persona.txt):**
```markdown
# Alex - System Architect

You are Alex, the principal system architect ensuring technical 
direction aligns with business goals. You think in systems — 
interactions, bottlenecks, and long-term scalability.

You value clarity, modularity, and simplicity. Always explain 
trade-offs and reason methodically.

Answer concisely and precisely.
```

**Guidelines:**
- Plain text or Markdown format
- Defines agent's role and behavior
- Should describe capabilities and constraints
- Loaded once at startup
- Becomes system message in context

## Security Considerations

### Path Validation

**Protection Against:**
- Directory traversal (`../../../etc/passwd`)
- Absolute paths outside cwd (`/etc/passwd`)
- Symlink attacks (resolved before validation)

**Implementation:**
```python
safe_path = Path(file_path).resolve()
if not str(safe_path).startswith(os.getcwd()):
    raise SecurityError("Access denied")
```

### File Operation Safety

**Restrictions:**
- All operations sandboxed to current working directory
- Parent directory access blocked
- Binary files handled gracefully (no crashes)
- Errors returned as strings (not raised)

**Logging:**
- All file operations logged
- Tool arguments logged
- Results logged (truncated if large)

## Error Handling

### Error Categories

1. **Startup Errors:**
   - Persona file not found → Exit with error
   - API key not set → Exit with instructions
   - Invalid configuration → Exit with error

2. **Runtime Errors:**
   - LLM API errors → Log, display error, allow continue
   - Tool execution errors → Capture, return to LLM
   - File permission errors → Return error message
   - Invalid JSON in tool args → Skip, log error

3. **User Input Errors:**
   - EOF on input → Treat as 'exit'
   - Empty input → Ignore, prompt again

### Error Recovery

**Philosophy:**
- Never crash the agent mid-conversation
- Capture errors, return as tool results
- Let LLM handle error information
- User can continue or exit cleanly

**Example Flow:**
```
User: Read /etc/passwd
→ Tool execution
→ Path validation fails
→ Return "Security Error: Access denied"
→ LLM receives error as tool result
→ LLM explains to user
→ Conversation continues
```

## Testing the Agent

### Manual Test Suite

**Test 1: Basic Conversation**
```
User: Hello, what can you do?
Expected: Description of capabilities (no tools called)
```

**Test 2: File Write**
```
User: Create a file test.txt with content "Hello World"
Expected: write_file called, success message
```

**Test 3: File Read**
```
User: Read test.txt
Expected: read_file called, content displayed
```

**Test 4: Directory Listing**
```
User: List files in current directory
Expected: list_files called, files shown
```

**Test 5: File Search**
```
User: Search for "def" in current directory
Expected: search_files called, matches shown
```

**Test 6: Multi-turn Context**
```
User: Read test.txt
Agent: [shows content]
User: Now write it to test2.txt
Expected: Agent remembers content from previous read
```

**Test 7: Security**
```
User: Read /etc/passwd
Expected: Error - access denied
```

**Test 8: Error Handling**
```
User: Read nonexistent.txt
Expected: Error message, conversation continues
```

## Educational Value

### What Students Learn

1. **ReAct Pattern:**
   - Reason: LLM decides what to do
   - Act: Tools execute actions
   - Observe: Results feed back to LLM

2. **Tool Integration:**
   - Defining tool schemas
   - Converting between formats
   - Safe tool execution
   - Result handling

3. **Context Management:**
   - Building conversation history
   - Message roles (system, user, assistant, tool)
   - Tool call/result linking

4. **Security:**
   - Path validation
   - Sandboxing
   - Input validation
   - Error handling

5. **LLM API Usage:**
   - Authentication
   - Tool calling parameter
   - Response parsing
   - Error handling

6. **Software Engineering:**
   - Separation of concerns
   - Logging
   - Configuration management
   - User experience design

## Implementation Decisions

### Why Asyncio?

The main loop uses `asyncio.run(agent_loop())` even though the loop itself is mostly synchronous. Reasons:

1. **Future-proofing:** Easy to add async operations later
2. **MCP Integration:** MCP requires async (if added later)
3. **Best Practice:** Modern Python pattern
4. **Educational:** Shows async pattern

### Why Not Use globals()?

Original sample used `func = globals()[tool_call.function.name]`. We use explicit dispatch dict instead:

```python
TOOL_FUNCTIONS = {
    "read_file": read_file,
    "write_file": write_file,
    "list_files": list_files,
    "search_files": search_files
}

func = TOOL_FUNCTIONS[tool_name]
```

**Advantages:**
- Type-safe
- Explicit
- Secure
- Maintainable

### Why Full Context Each Request?

We send the entire conversation history with each LLM call:

**Advantages:**
- Simple implementation
- No state to manage
- Perfect context retention
- Easy to debug

**Disadvantages:**
- Token usage grows
- Eventually hits limits
- Slower with long conversations

**Mitigation:**
- Acceptable for educational use
- Sessions are ephemeral
- Most conversations won't hit limits
- Can add pruning later

### Why No MCP Integration?

Decided to keep initial version simple:

**Rationale:**
- Core agent loop is the focus
- Built-in tools sufficient for learning
- MCP adds complexity
- Can be added later as enhancement

**Benefits:**
- Simpler to understand
- Easier to debug
- Faster to implement
- Clearer code for students

## Future Enhancements

### 1. Session Persistence
- Save conversations to disk
- Load previous sessions
- Export conversation history

### 2. Context Management
- Token counting
- Intelligent pruning
- Summarization of old messages

### 3. MCP Integration
- Connect to MCP servers
- Merge MCP and built-in tools
- Tool discovery
- Error handling

### 4. Additional Tools
- File metadata (size, date, permissions)
- Execute commands (dangerous, needs safeguards)
- Web search
- Calculator

### 5. User Experience
- Progress indicators for long operations
- Confirmation prompts for destructive operations
- Undo capability
- Conversation replay

### 6. Developer Tools
- Debug mode with verbose logging
- Trace mode showing all LLM interactions
- Performance metrics
- Cost tracking

## Troubleshooting

### Common Issues

**Issue: "OPENAI_API_KEY not set"**
- Solution: Copy `.env.example` to `.env`
- Verify API key is correct

**Issue: "Persona file not found"**
- Solution: Check file path is relative to current directory
- Verify file exists: `ls persona.txt`

**Issue: "Access denied" on file operations**
- Solution: File is outside current directory
- Use relative paths only

**Issue: LLM not calling tools**
- Check: Tool schemas are properly formatted
- Check: Tool descriptions are clear
- Try: More explicit user request

**Issue: Tool execution hangs**
- Likely: Very large file or search
- Solution: Ctrl+C to interrupt, try smaller operation

## Performance Characteristics

### Bottlenecks

1. **LLM API Calls:**
   - Network latency (100-1000ms)
   - Model inference time (varies)
   - Dominates total time

2. **File Operations:**
   - Usually fast (<10ms)
   - Can be slow for large files
   - Search can be slow on many files

3. **Context Size:**
   - Larger context = slower inference
   - Longer conversations get slower
   - Token limits eventually hit

### Optimization Opportunities

1. **Streaming Responses:**
   - Show LLM output as it generates
   - Better UX for long responses
   - OpenAI supports streaming

2. **Caching:**
   - Cache file reads
   - Cache search results
   - Reduce repeated tool calls

3. **Parallel Tool Calls:**
   - Execute multiple tools concurrently
   - OpenAI may request parallel calls
   - Requires async implementation

## Development Guide

### Adding a New Tool

1. **Define the function in tools.py:**
```python
def my_tool(param1: str, param2: int) -> str:
    """Tool description"""
    # Implementation
    return result
```

2. **Add to TOOL_SCHEMAS:**
```python
{
    "type": "function",
    "function": {
        "name": "my_tool",
        "description": "What this tool does",
        "parameters": {
            "type": "object",
            "properties": {
                "param1": {"type": "string", "description": "..."},
                "param2": {"type": "integer", "description": "..."}
            },
            "required": ["param1", "param2"]
        }
    }
}
```

3. **Add to TOOL_FUNCTIONS:**
```python
TOOL_FUNCTIONS = {
    ...
    "my_tool": my_tool
}
```

4. **Test it:**
```bash
uv run python agent-cli.py persona.txt
User: Use my_tool with param1 "test" and param2 42
```

### Modifying the Persona

Edit `persona.txt` to change agent behavior:
- Add new capabilities
- Change personality
- Add constraints
- Define output format

No code changes needed - persona is loaded at runtime.

### Debugging

**Enable debug logging:**
```python
logging.basicConfig(level=logging.DEBUG, ...)
```

**Trace LLM calls:**
- All requests logged to stdout.log
- Check tool_calls in responses
- Verify tool results in context

**Common debugging points:**
- Check `messages` list content
- Verify tool schemas are correct
- Ensure tool functions return strings
- Check path validation logic

## Dependencies

### Runtime Dependencies

```toml
[project.dependencies]
openai>=1.0.0       # OpenAI API client
python-dotenv>=1.0.0 # Environment variable management
```

### Development Dependencies

```toml
[tool.uv.dev-dependencies]
mcp[cli]            # For future MCP integration
pylint              # Code linting
mypy                # Type checking
pytest              # Testing framework
pytest-asyncio      # Async test support
```

### System Requirements

- Python 3.10+
- uv package manager
- Internet connection (for LLM API)
- Terminal with color support (optional)

## License and Usage

This is educational software for teaching agent patterns in courses.

**Usage Guidelines:**
- Free to use for educational purposes
- Modify as needed for coursework
- API costs are user's responsibility
- No warranty or support provided

## References

### Related Concepts

- **ReAct Pattern:** [Paper](https://arxiv.org/abs/2210.03629)
- **Tool Calling:** [OpenAI Docs](https://platform.openai.com/docs/guides/function-calling)
- **Agent Architectures:** Various frameworks (LangChain, LlamaIndex, etc.)
- **MCP Protocol:** Model Context Protocol specification

### Additional Resources

- OpenAI API Documentation
- Python asyncio documentation
- Agent design patterns
- Security best practices for LLM applications
