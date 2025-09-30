# Browser Compiler - Natural Language to Selenium Automation

A sophisticated preprocessor agent system that converts natural language workflows into structured, validated Selenium action plans using GPT and strict JSON schema validation.

## Overview

The Browser Compiler system consists of three main components:

1. **Preprocessor Agent** - Converts natural language to structured JSON using the BROWSER-COMPILER prompt
2. **Action Plan Executor** - Executes structured JSON plans using the existing GPTSeleniumAgent
3. **Main Orchestrator** - Coordinates the entire pipeline with comprehensive CLI interface

## Features

- ✅ **Deterministic Planning** - Converts natural language to validated JSON action plans
- ✅ **Strict Schema Validation** - Ensures all generated plans conform to JSON Schema Draft 2020-12
- ✅ **Robust Selectors** - Prefers CSS selectors with fallback to XPath when needed
- ✅ **Smart Waits** - Uses explicit waits instead of fixed sleeps for reliability
- ✅ **Error Handling** - Configurable retry logic and error policies
- ✅ **Secret Management** - Secure handling of passwords and sensitive data
- ✅ **Multiple Input Modes** - Support for direct text, files, or pre-compiled action plans

## Installation

1. Install additional dependencies:
```bash
pip install -r requirements_compiler.txt
```

2. Set up your OpenAI API key:
```bash
export OPENAI_API_KEY="your-api-key-here"
```

3. Download ChromeDriver and note its path

## Quick Start

### Basic Usage

```bash
# Simple workflow execution
python browser_compiler.py \
  --workflow "Go to Google and search for cats" \
  --chromedriver-path /usr/local/bin/chromedriver

# Load workflow from file
python browser_compiler.py \
  --workflow-file examples/google_wikipedia_workflow.txt \
  --chromedriver-path /usr/local/bin/chromedriver \
  --headless

# Compile only (don't execute)
python browser_compiler.py \
  --workflow "Go to example.com and click login" \
  --compile-only \
  --output my_plan.json
```

### Advanced Usage

```bash
# Execute with secrets and context
export SECRET_PASSWORD="mypassword"
python browser_compiler.py \
  --workflow "Go to example.com, login with username 'user' and password, then navigate to dashboard" \
  --chromedriver-path /usr/local/bin/chromedriver \
  --base-url "https://example.com" \
  --locale "en-US"

# Execute existing action plan
python browser_compiler.py \
  --action-plan compiled_plan.json \
  --execute-only \
  --chromedriver-path /usr/local/bin/chromedriver
```

## Workflow Syntax

The system understands natural language instructions and converts them to precise Selenium actions:

### Navigation
- "Go to Google.com" → `goTo` action
- "Navigate to https://example.com" → `goTo` action

### Element Finding & Interaction
- "Find all textareas" → CSS selector `textarea`
- "Find the first visible textarea" → CSS selector with `visibleOnly: true, nth: 0`
- "Click on the login button" → `click` action with button selector
- "Find links to Wikipedia" → `a[href*="wikipedia.org"]`

### Text Input
- "Type 'hello world'" → `type` action with literal text
- "Type password and press enter" → `type` + `pressKeys` actions
- "Enter username 'john'" → `type` action

### Waits
- "Wait 2 seconds" → `wait` action with `durationMs: 2000`
- "Wait for page to load" → `waitFor` with `documentReady`
- "Wait for element to appear" → `waitFor` with `elementVisible`

### Advanced Actions
- "Scroll to bottom" → `scroll` action
- "Take screenshot" → `screenshot` action
- "Switch to frame" → `switchToFrame` action

## JSON Schema Structure

The system validates all generated plans against a strict JSON schema:

```json
{
  "schemaVersion": "1.0",
  "planId": "unique-plan-id",
  "metadata": {
    "baseUrl": "https://example.com",
    "locale": "en-US"
  },
  "variables": {
    "key": "value"
  },
  "onError": {
    "policy": "abort"
  },
  "steps": [
    {
      "id": "s01",
      "action": "goTo",
      "url": "https://google.com"
    },
    {
      "id": "s02",
      "action": "waitFor",
      "condition": {
        "type": "documentReady",
        "timeoutMs": 15000
      }
    }
  ]
}
```

## Supported Actions

| Action | Description | Required Fields |
|--------|-------------|-----------------|
| `goTo` | Navigate to URL | `url` |
| `wait` | Fixed delay | `durationMs` |
| `waitFor` | Conditional wait | `condition` |
| `click` | Click element | `target` |
| `type` | Enter text | `target`, `text` |
| `pressKeys` | Press keys | `target`, `keys` |
| `hover` | Hover over element | `target` |
| `scroll` | Scroll page/element | `target`, `scroll` |
| `selectOption` | Select dropdown option | `target`, `option` |
| `switchToFrame` | Switch to iframe | `frame` |
| `switchToDefaultContent` | Return to main content | - |
| `switchToWindow` | Switch browser window | `window` |
| `screenshot` | Take screenshot | `screenshot` |
| `assert` | Assert condition | `assert` |

## Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | OpenAI API key (required) |
| `SECRET_*` | Secrets accessible via `secretRef` |
| `BROWSER_*` | Runtime context variables |

## Examples

### Example 1: Google Search
```bash
python browser_compiler.py \
  --workflow-file examples/google_wikipedia_workflow.txt \
  --chromedriver-path /usr/local/bin/chromedriver
```

### Example 2: Login Flow
```bash
export SECRET_PASSWORD="mypassword"
python browser_compiler.py \
  --workflow "Go to example.com, click login, enter username 'testuser', enter password, click submit" \
  --chromedriver-path /usr/local/bin/chromedriver \
  --save-plan
```

## Architecture

```
Natural Language Input
         ↓
   Preprocessor Agent (BROWSER-COMPILER)
         ↓
   JSON Schema Validation
         ↓
   Action Plan Executor
         ↓
   GPTSeleniumAgent
         ↓
   Browser Automation
```

## Error Handling

The system includes comprehensive error handling:

- **Schema Validation** - All plans must pass JSON schema validation
- **Retry Logic** - Configurable retry attempts with intervals
- **Error Policies** - Choose between `abort` or `continue` on errors
- **Timeout Management** - Explicit timeouts for all wait conditions

## Troubleshooting

### Common Issues

1. **Schema Validation Errors**
   - Check that the generated JSON matches the schema
   - Verify all required fields are present

2. **Element Not Found**
   - Use more specific selectors
   - Add explicit waits before interactions

3. **Timeout Issues**
   - Increase timeout values in wait conditions
   - Check network connectivity

### Debug Mode

Enable debug mode for detailed logging:
```bash
python browser_compiler.py --workflow "..." --debug --verbose
```

## Contributing

The system is designed to be extensible:

1. **Add New Actions** - Extend `ActionPlanExecutor` with new action methods
2. **Custom Selectors** - Add new selector types to `SELECTOR_TYPE_MAP`
3. **Enhanced Waits** - Add new wait conditions to the schema and executor

## License

Same as the parent FareHarborBrowserPilot project.
