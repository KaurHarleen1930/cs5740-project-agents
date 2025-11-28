#!/usr/bin/env python3
"""
Educational Command-Line Agent Client
Demonstrates the ReAct (Reasoning + Acting) pattern with file operation tools.
"""
import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from datetime import datetime

from openai import OpenAI, OpenAIError
from dotenv import load_dotenv

from tools import TOOL_SCHEMAS, TOOL_FUNCTIONS


# ANSI color codes for status indicators
class Colors:
    RESET = '\033[0m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'


def setup_logging():
    """Configure logging to file with formatted output"""
    log_format = '%(asctime)s - %(levelname)s - %(message)s'
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            logging.FileHandler('stdout.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


logger = setup_logging()


def status_message(message: str, status_type: str = "INFO"):
    """
    Print a colored status message.
    
    Args:
        message: The message to display
        status_type: Type of status (INFO, TOOL, LLM, ERROR, SUCCESS)
    """
    colors = {
        "INFO": Colors.CYAN,
        "TOOL": Colors.YELLOW,
        "LLM": Colors.MAGENTA,
        "ERROR": Colors.RED,
        "SUCCESS": Colors.GREEN,
        "USER": Colors.BLUE
    }
    
    color = colors.get(status_type, Colors.RESET)
    print(f"{color}[STATUS:{status_type}]{Colors.RESET} {message}")
    logger.info(f"[{status_type}] {message}")


def get_multiline_input() -> str:
    """
    Get multi-line input from user, terminated by empty line.
    
    Returns:
        User input as a string
    """
    status_message("Enter your message (empty line to submit):", "USER")
    print("You: ", end="", flush=True)
    
    lines = []
    try:
        while True:
            line = input()
            if line == "":
                if lines:  # Only break if we have some input
                    break
                else:
                    continue  # Ignore leading empty lines
            lines.append(line)
    except EOFError:
        return "exit"
    
    return "\n".join(lines)


def load_persona(persona_file: str) -> str:
    """
    Load persona content from file.
    
    Args:
        persona_file: Path to persona file
        
    Returns:
        Persona content as string
        
    Raises:
        FileNotFoundError: If persona file doesn't exist
    """
    persona_path = Path(persona_file)
    
    if not persona_path.exists():
        status_message(f"Persona file not found: {persona_file}", "ERROR")
        raise FileNotFoundError(f"Persona file not found: {persona_file}")
    
    status_message(f"Loading persona from {persona_file}", "INFO")
    persona = persona_path.read_text(encoding='utf-8')
    logger.info(f"Loaded persona ({len(persona)} characters)")
    
    return persona


def execute_tool(tool_name: str, arguments: dict) -> str:
    """
    Execute a tool function with given arguments.
    
    Args:
        tool_name: Name of the tool to execute
        arguments: Dictionary of arguments to pass to the tool
        
    Returns:
        Tool execution result as string
    """
    status_message(f"Executing tool: {tool_name}", "TOOL")
    logger.info(f"Tool call: {tool_name}({json.dumps(arguments)})")
    
    if tool_name not in TOOL_FUNCTIONS:
        error_msg = f"Unknown tool: {tool_name}"
        status_message(error_msg, "ERROR")
        return error_msg
    
    try:
        func = TOOL_FUNCTIONS[tool_name]
        result = func(**arguments)
        logger.info(f"Tool result: {result[:200]}...")  # Log first 200 chars
        return result
    except Exception as e:
        error_msg = f"Tool execution error: {str(e)}"
        status_message(error_msg, "ERROR")
        logger.error(error_msg, exc_info=True)
        return error_msg


async def agent_loop(persona_file: str):
    """
    Main agent conversation loop.
    
    Args:
        persona_file: Path to the persona file
    """
    # Load environment variables
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "http://aitools.cs.vt.edu:7860/v1/opensource")
    model = os.getenv("OPENAI_MODEL", "open-gpt-oss-120b")
    
    if not api_key:
        status_message("OPENAI_API_KEY not set in environment", "ERROR")
        print("\nPlease set your API key in .env file:")
        print("OPENAI_API_KEY=your-key-here")
        return 1
    
    # Create OpenAI client
    status_message(f"Initializing OpenAI client (model: {model})", "INFO")
    client = OpenAI(api_key=api_key, base_url=base_url)
    
    # Load persona
    try:
        persona = load_persona(persona_file)
    except FileNotFoundError:
        return 1
    
    # Initialize conversation with system message
    messages = [{"role": "system", "content": persona}]
    
    status_message("Agent ready! Type your message (empty line to submit), or 'exit'/'quit' to end.", "SUCCESS")
    print("\n" + "="*60 + "\n")
    
    while True:
        # Get user input
        user_input = get_multiline_input()
        
        if user_input.lower().strip() in ['exit', 'quit']:
            status_message("Ending session. Goodbye!", "INFO")
            break
        
        if not user_input.strip():
            continue
        
        # Add user message to context
        messages.append({"role": "user", "content": user_input})
        logger.info(f"User: {user_input}")
        
        try:
            # Call LLM
            status_message("Calling LLM...", "LLM")
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto"
            )
            
            msg = response.choices[0].message
            logger.info(f"LLM response: finish_reason={response.choices[0].finish_reason}")
            
            # Handle tool calls
            if msg.tool_calls:
                status_message(f"LLM wants to use {len(msg.tool_calls)} tool(s)", "LLM")
                
                # Add assistant message with tool calls to context
                messages.append({
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": tc.type,
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        }
                        for tc in msg.tool_calls
                    ]
                })
                
                # Execute each tool call
                for tool_call in msg.tool_calls:
                    tool_name = tool_call.function.name
                    
                    try:
                        arguments = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError as e:
                        status_message(f"Invalid JSON in tool arguments: {e}", "ERROR")
                        arguments = {}
                    
                    # Execute the tool
                    result = execute_tool(tool_name, arguments)
                    
                    # Add tool result to context
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    })
                    
                    # Display tool result
                    print(f"\n{Colors.YELLOW}[TOOL:{tool_name}]{Colors.RESET}")
                    print(f"{result}\n")
                
                # After tool execution, loop back to get LLM response
                # Call LLM again to get final response
                status_message("Getting LLM response after tool execution...", "LLM")
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    tools=TOOL_SCHEMAS,
                    tool_choice="auto"
                )
                
                msg = response.choices[0].message
                
                # Check if LLM wants to call more tools (loop prevention)
                if msg.tool_calls:
                    status_message("LLM wants to call more tools - processing...", "LLM")
                    # Add to messages and continue loop
                    messages.append({
                        "role": "assistant",
                        "content": msg.content,
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": tc.type,
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments
                                }
                            }
                            for tc in msg.tool_calls
                        ]
                    })
                    continue
            
            # Display direct response from LLM
            if msg.content:
                messages.append({"role": "assistant", "content": msg.content})
                print(f"\n{Colors.GREEN}Assistant:{Colors.RESET}")
                print(f"{msg.content}\n")
                logger.info(f"Assistant: {msg.content}")
            
            print("\n" + "="*60 + "\n")
            
        except OpenAIError as e:
            status_message(f"OpenAI API error: {str(e)}", "ERROR")
            logger.error(f"OpenAI API error: {str(e)}", exc_info=True)
            print("\nAn error occurred. You can continue or type 'exit' to quit.\n")
            
        except Exception as e:
            status_message(f"Unexpected error: {str(e)}", "ERROR")
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            print("\nAn error occurred. You can continue or type 'exit' to quit.\n")
    
    return 0


def main():
    """Entry point"""
    if len(sys.argv) != 2:
        print("Usage: python agent-cli.py <persona_file>")
        print("\nExample:")
        print("  python agent-cli.py persona.txt")
        return 1
    
    persona_file = sys.argv[1]
    
    try:
        return asyncio.run(agent_loop(persona_file))
    except KeyboardInterrupt:
        status_message("Interrupted by user", "INFO")
        return 0
    except Exception as e:
        status_message(f"Fatal error: {str(e)}", "ERROR")
        logger.error(f"Fatal error: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
