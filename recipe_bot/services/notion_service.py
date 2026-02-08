"""Notion schema fetching and caching service."""
import json
import logging
import re
import subprocess
from datetime import datetime

logger = logging.getLogger(__name__)


def _extract_json(text: str) -> str:
    """Extract JSON from Claude output that may contain markdown or text.

    Args:
        text: Raw Claude CLI output

    Returns:
        Extracted JSON string

    Raises:
        ValueError: If no JSON found
    """
    # Try to find JSON in markdown code block
    code_block = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if code_block:
        return code_block.group(1)

    # Try to find raw JSON object
    json_match = re.search(r'(\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})', text, re.DOTALL)
    if json_match:
        return json_match.group(1)

    raise ValueError("No JSON object found in output")


class NotionSchemaService:
    """Service for fetching and caching Notion database schema."""

    def __init__(self, datasource_id: str, cache_ttl: int):
        """Initialize Notion schema service.

        Args:
            datasource_id: Notion database ID
            cache_ttl: Cache TTL in seconds
        """
        self.datasource_id = datasource_id
        self.cache_ttl = cache_ttl
        self.cached_schema = None
        self.cache_time = None

    def get_schema(self) -> dict:
        """Get schema with caching.

        Returns:
            Schema dictionary with properties
        """
        now = datetime.now()

        # Check cache
        if self.cached_schema and self.cache_time:
            age = (now - self.cache_time).total_seconds()
            if age < self.cache_ttl:
                logger.debug(f"Using cached schema (age: {age:.0f}s)")
                return self.cached_schema

        # Fetch fresh
        logger.info("Fetching fresh schema from Notion")
        logger.debug("Starting schema fetch subprocess...")
        try:
            schema = self._fetch_schema()
            logger.debug(f"Schema fetch completed: {len(schema.get('tags', []))} tags, {len(schema.get('cuisines', []))} cuisines")
            self.cached_schema = schema
            self.cache_time = now
            return schema
        except Exception as e:
            logger.warning(f"Schema fetch failed: {e}, using fallback")
            return self._fallback_schema()

    def _fetch_schema(self) -> dict:
        """Fetch fresh schema from Notion via Claude CLI.

        Returns:
            Schema dictionary
        """
        logger.debug("Executing Claude CLI for schema fetch (timeout=60s)")
        prompt = f"""Use the mcp__claude_ai_Notion__notion-fetch tool to read the schema for data source: {self.datasource_id}

Return ONLY a JSON object with this format:
{{
  "tags": ["Vegetarian", "Vegan", "Quick", ...],
  "cuisines": ["Indian", "Thai", "Chinese", ...]
}}"""

        result = subprocess.run(
            ['claude', '-p', '--allowed-tools', 'mcp__claude_ai_Notion__notion-fetch'],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=60
        )
        logger.debug(f"Schema subprocess completed with returncode={result.returncode}")

        if result.returncode != 0:
            raise Exception(f"Claude failed: {result.stderr}")

        # Add debug logging
        logger.debug(f"Claude stdout length: {len(result.stdout)}")
        if result.stdout:
            logger.debug(f"First 200 chars: {result.stdout[:200]}")

        # Extract and parse JSON from output
        try:
            json_str = _extract_json(result.stdout.strip())
            return json.loads(json_str)
        except (ValueError, json.JSONDecodeError) as e:
            logger.error(f"Failed to parse JSON from output: {e}")
            logger.debug(f"Raw output: {result.stdout[:500]}")
            raise Exception(f"Invalid JSON in Claude output: {e}")

    def _fallback_schema(self) -> dict:
        """Return hardcoded fallback schema.

        Returns:
            Fallback schema dictionary
        """
        return {
            'tags': ['Vegetarian', 'Vegan', 'Quick', 'Curry', 'Comfort Food',
                     'Healthy', 'Chicken', 'Beef', 'Pork', 'Lamb', 'Fish',
                     'Seafood', 'Tofu', 'Eggs'],
            'cuisines': ['Indian', 'Thai', 'Chinese', 'Italian', 'Mexican', 'Other']
        }
