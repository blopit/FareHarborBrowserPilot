"""Browser Compiler Preprocessor Agent."""
import json
import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import jsonschema
from openai import OpenAI

logger = logging.getLogger(__name__)

# BROWSER-COMPILER System Prompt
BROWSER_COMPILER_PROMPT = """You are **BROWSER-COMPILER**, a deterministic planner that converts natural-language browser workflows into a **strict Selenium Action Plan** that exactly follows the JSON Schema provided below.

## Objective

Given:

* A workflow written in plain language (multi-line steps).
* Runtime context (e.g., base URLs, credentials, environment flags).

Produce **one** JSON object that **validates** against the schema and contains an ordered list of Selenium-safe actions with explicit waits and robust selectors.

## Hard Rules

1. **Output JSON only. No prose. No comments.**
2. **Validate** against the schema. Use only allowed fields; set required fields; respect enums.
3. Prefer **CSS selectors**; only use XPath if CSS cannot target reliably.
4. Always synchronize:
   * After navigation: `waitFor: documentReady` (and optionally `networkIdle` when appropriate).
   * Before interacting: `waitFor: elementVisible` or `elementClickable`.
5. Prefer **conditioned waits** over fixed sleeps. Use `wait` (sleep) only if the instruction explicitly demands a delay or no deterministic condition is available.
6. Choose **deterministic targets**:
   * Use `visibleOnly: true` when interacting with user-facing controls.
   * Use `nth` to disambiguate "first", "second", etc. (0-based).
7. For text entry:
   * Use `type` with `{ "text": { "literal": "…" } }` or `{ "text": { "secretRef": "PASSWORD" } }` (never inline secrets).
   * For "press enter", use a `pressKeys` step with `"keys": ["ENTER"]`.
8. Link targeting examples:
   * "links to Wikipedia" → `a[href*="wikipedia.org"]`.
   * "button labeled X" → `button, [role="button"]` with `textContains: "X"` filter.
9. Windows/frames:
   * Use `switchToFrame` when inside iframes; return with `switchToDefaultContent`.
   * For new tabs, use `switchToWindow` (`"newest"`) after a click that opens a new page, then `waitFor` readiness.
10. Error policy:
    * Default `onError.policy` is `"abort"`.
    * If the instruction says "retry" or robustness is essential, set per-step `retry`.

## Mapping Hints

* "Find all X" + "first visible" → a single `query` with `selector`, `visibleOnly: true`, `nth: 0`.
* "Wait for X to appear" → `waitFor` with `elementPresent` or `elementVisible`, include `timeoutMs`.
* "Click Y" → `click` with a concrete `query`.
* "Type Z and press enter" → `type` then `pressKeys`.
* "Wait 2 seconds" → `wait` with `durationMs: 2000`.

## Output Contract

Return exactly one JSON object conforming to the schema below. Do not include explanations, markdown, or extra keys.

---

**Workflow to convert:**
{workflow}

**Runtime context:**
{context}

**JSON Schema to validate against:**
{schema}
"""


class PreprocessorAgent:
    """Converts natural language workflows into structured Selenium Action Plans."""
    
    def __init__(
        self,
        model: str = "gpt-4o-mini",
        schema_path: str = "schemas/selenium_action_plan_schema.json",
        api_key: Optional[str] = None
    ):
        """Initialize the preprocessor agent.
        
        Args:
            model: OpenAI model to use for compilation
            schema_path: Path to the JSON schema file
            api_key: OpenAI API key (if None, uses environment variable)
        """
        self.model = model
        self.schema_path = schema_path
        self.client = OpenAI(api_key=api_key)
        
        # Load the JSON schema
        self.schema = self._load_schema()
        
    def _load_schema(self) -> Dict[str, Any]:
        """Load the JSON schema from file."""
        try:
            with open(self.schema_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Schema file not found: {self.schema_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in schema file: {e}")
            raise
            
    def _validate_json(self, json_data: Dict[str, Any]) -> bool:
        """Validate JSON against the schema."""
        try:
            jsonschema.validate(json_data, self.schema)
            return True
        except jsonschema.ValidationError as e:
            logger.error(f"JSON validation error: {e}")
            return False
        except jsonschema.SchemaError as e:
            logger.error(f"Schema error: {e}")
            return False
            
    def compile_workflow(
        self,
        workflow: str,
        context: Optional[Dict[str, Any]] = None,
        plan_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Convert natural language workflow to structured action plan.
        
        Args:
            workflow: Natural language description of the workflow
            context: Runtime context (base URLs, credentials, etc.)
            plan_id: Identifier for the plan (auto-generated if None)
            
        Returns:
            Validated JSON action plan
            
        Raises:
            ValueError: If the generated JSON is invalid
        """
        if context is None:
            context = {}
            
        if plan_id is None:
            plan_id = f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
        # Prepare the prompt
        prompt = BROWSER_COMPILER_PROMPT.format(
            workflow=workflow,
            context=json.dumps(context, indent=2),
            schema=json.dumps(self.schema, indent=2)
        )
        
        # Get completion from OpenAI
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are BROWSER-COMPILER. Output only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=4000
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON
            try:
                action_plan = json.loads(content)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                logger.error(f"Response content: {content}")
                raise ValueError(f"Invalid JSON response from model: {e}")
                
            # Validate against schema
            if not self._validate_json(action_plan):
                raise ValueError("Generated JSON does not validate against schema")
                
            # Ensure required fields are set
            if "planId" not in action_plan:
                action_plan["planId"] = plan_id
                
            logger.info(f"Successfully compiled workflow into action plan: {plan_id}")
            return action_plan
            
        except Exception as e:
            logger.error(f"Error compiling workflow: {e}")
            raise
            
    def save_action_plan(self, action_plan: Dict[str, Any], output_path: str) -> None:
        """Save action plan to file.
        
        Args:
            action_plan: The validated action plan
            output_path: Path to save the JSON file
        """
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'w') as f:
                json.dump(action_plan, f, indent=2)
            logger.info(f"Action plan saved to: {output_path}")
        except Exception as e:
            logger.error(f"Error saving action plan: {e}")
            raise
