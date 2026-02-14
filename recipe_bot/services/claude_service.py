"""Claude CLI execution service (async)."""
import asyncio
import json
import logging
import re

logger = logging.getLogger(__name__)


class ClaudeService:
    """Service for executing Claude CLI commands in prompt mode."""

    def __init__(self, timeout: int, model: str):
        self.timeout = timeout
        self.model = model

    async def run_prompt(self, prompt: str) -> dict:
        """Execute Claude CLI and return parsed JSON response.

        Args:
            prompt: Prompt text to send to Claude

        Returns:
            Parsed JSON dict from Claude's response

        Raises:
            RuntimeError: On non-zero exit or invalid JSON
            asyncio.TimeoutError: On timeout
        """
        logger.debug(f"run_prompt: prompt length {len(prompt)}")

        proc = await asyncio.create_subprocess_exec(
            'claude', '-p', '--model', self.model, '--output-format', 'json',
            '--dangerously-skip-permissions',
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=prompt.encode()),
            timeout=self.timeout,
        )

        stdout_text = stdout.decode()
        stderr_text = stderr.decode()

        logger.info(f"Claude exit code: {proc.returncode}")
        logger.debug(f"STDOUT: {stdout_text[:500]}")
        if stderr_text:
            logger.debug(f"STDERR: {stderr_text[:500]}")

        if proc.returncode != 0:
            raise RuntimeError(f"Claude CLI failed (exit {proc.returncode}): {stderr_text[:300]}")

        return self._parse_response(stdout_text)

    def _parse_response(self, raw: str) -> dict:
        """Parse Claude JSON output, unwrapping the envelope and inner JSON."""
        # Parse the outer envelope: {"result": "..."}
        envelope = json.loads(raw)
        content = envelope.get('result', raw)

        # Strip markdown code fences if present
        content = re.sub(r'^```(?:json)?\s*', '', content.strip())
        content = re.sub(r'\s*```$', '', content.strip())

        return json.loads(content)
