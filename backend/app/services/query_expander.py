"""
Query Expander Agent.

Uses Mistral Small (via OpenRouter) to generate highly optimized, 
platform-agnostic search queries from a raw claim.
"""

import json
import logging
from app.config import settings
from app.services.openrouter_client import get_openrouter_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert search query generator for a fact-checking and journalism platform.
Your job is to take a raw claim and convert it into high-yield search queries.

Rules:
1. Generate exactly 3 optimized search queries.
2. Query 1: A direct, literal search of the key entities and the event.
3. Query 2: A broader keyword-focused search (dropping prepositions and minor words) focusing on the core action/location.
4. Query 3: A search targeting reporting context (e.g., adding words like "report", "casualties", "timeline", "confirmed").
5. Return ONLY a valid JSON array of exactly 3 strings. Do not include any conversational text.

Example input: "Pakistan hospital strike killed 400 people"
Example output:
[
  "Pakistan hospital strike 400 killed",
  "Pakistan airstrike hospital casualties",
  "Pakistan hospital bombing death toll report"
]
"""

def generate_search_queries(claim: str) -> list[str]:
    """
    Generate optimized search queries for a given claim using Mistral Small.
    """
    logger.info(f"🔍 Generating search queries for: '{claim}'")

    if not claim or not claim.strip():
        return []

    try:
        client = get_openrouter_client()
        response = client.chat.completions.create(
            model=settings.MODEL_QUERY_EXPANDER,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Claim:\n{claim}"},
            ],
            temperature=0.3,
            max_tokens=150,
        )

        content = response.choices[0].message.content.strip()
        
        try:
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
                
            queries = json.loads(content)
            if isinstance(queries, list) and all(isinstance(q, str) for q in queries):
                logger.info(f"✅ Generated queries: {queries}")
                return queries
            else:
                raise ValueError("LLM did not return a list of strings")
                
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON array from Query Expander.")
            # Fallback
            return [claim]

    except Exception as e:
        logger.error(f"❌ Query expansion failed: {e}")
        # Fallback to the raw claim
        return [claim]
