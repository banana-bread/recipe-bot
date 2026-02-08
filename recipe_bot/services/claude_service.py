"""Claude CLI execution service."""
import logging
import subprocess

logger = logging.getLogger(__name__)


class ClaudeService:
    """Service for executing Claude CLI commands in prompt mode."""

    def __init__(self, timeout: int):
        """Initialize Claude service.

        Args:
            timeout: Timeout in seconds for Claude CLI execution
        """
        self.timeout = timeout
        self.allowed_tools = [
            'Read',
            'mcp__claude_ai_Notion__notion-fetch',
            'mcp__claude_ai_Notion__notion-create-pages'
        ]

    def run_prompt(self, prompt: str) -> subprocess.CompletedProcess:
        """Execute Claude CLI with given prompt.

        Args:
            prompt: Prompt text to send to Claude

        Returns:
            Completed process result
        """
        logger.debug(f"Entered run_prompt with prompt length {len(prompt)}")
        tools_arg = ' '.join(self.allowed_tools)
        logger.debug(f"Starting Claude CLI subprocess (timeout={self.timeout}s)...")

        result = subprocess.run(
            ['claude', '-p', '--allowed-tools', tools_arg],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=self.timeout
        )

        logger.info(f"Claude exit code: {result.returncode}")
        logger.debug(f"STDOUT: {result.stdout[:500]}")
        if result.stderr:
            logger.debug(f"STDERR: {result.stderr[:500]}")

        return result
