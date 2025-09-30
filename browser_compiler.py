#!/usr/bin/env python3
"""
Browser Compiler - Main orchestrator script for the preprocessor agent system.

This script integrates the BROWSER-COMPILER preprocessor agent with the existing
GPTSeleniumAgent to provide a complete natural language to browser automation pipeline.

Usage:
    python browser_compiler.py --workflow "Go to Google and search for cats" --chromedriver-path /path/to/chromedriver
    python browser_compiler.py --workflow-file workflow.txt --headless
    python browser_compiler.py --action-plan action_plan.json --execute-only
"""

import argparse
import json
import logging
import os
import sys
from typing import Dict, Any, Optional

# Add the browserpilot package to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'browserpilot'))

from browserpilot.agents.preprocessor_agent import PreprocessorAgent
from browserpilot.agents.action_plan_executor import ActionPlanExecutor
from browserpilot.agents.gpt_selenium_agent import GPTSeleniumAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_workflow_from_file(file_path: str) -> str:
    """Load workflow from a text file."""
    try:
        with open(file_path, 'r') as f:
            return f.read().strip()
    except FileNotFoundError:
        logger.error(f"Workflow file not found: {file_path}")
        raise
    except Exception as e:
        logger.error(f"Error reading workflow file: {e}")
        raise


def load_action_plan_from_file(file_path: str) -> Dict[str, Any]:
    """Load action plan from a JSON file."""
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"Action plan file not found: {file_path}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in action plan file: {e}")
        raise
    except Exception as e:
        logger.error(f"Error reading action plan file: {e}")
        raise


def create_runtime_context(args) -> Dict[str, Any]:
    """Create runtime context from command line arguments."""
    context = {}
    
    if args.base_url:
        context["baseUrl"] = args.base_url
        
    if args.locale:
        context["locale"] = args.locale
        
    # Add any environment variables that start with BROWSER_
    for key, value in os.environ.items():
        if key.startswith("BROWSER_"):
            context[key] = value
            
    return context


def create_secrets_dict(args) -> Dict[str, str]:
    """Create secrets dictionary from command line arguments and environment."""
    secrets = {}
    
    # Load from environment variables that start with SECRET_
    for key, value in os.environ.items():
        if key.startswith("SECRET_"):
            secret_name = key[7:]  # Remove "SECRET_" prefix
            secrets[secret_name] = value
            
    # Add password if provided
    if args.password:
        secrets["PASSWORD"] = args.password
        
    return secrets


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Browser Compiler - Convert natural language to browser automation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compile and execute a workflow
  python browser_compiler.py --workflow "Go to Google and search for cats" --chromedriver-path /usr/local/bin/chromedriver
  
  # Load workflow from file
  python browser_compiler.py --workflow-file my_workflow.txt --headless
  
  # Execute existing action plan
  python browser_compiler.py --action-plan action_plan.json --execute-only
  
  # Compile only (don't execute)
  python browser_compiler.py --workflow "Go to example.com" --compile-only --output compiled_plan.json
  
Environment Variables:
  OPENAI_API_KEY - OpenAI API key for the preprocessor agent
  SECRET_PASSWORD - Password to use in workflows (referenced as secretRef: "PASSWORD")
  BROWSER_* - Any variable starting with BROWSER_ will be added to runtime context
        """
    )
    
    # Workflow input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--workflow", 
        help="Natural language workflow description"
    )
    input_group.add_argument(
        "--workflow-file", 
        help="Path to file containing workflow description"
    )
    input_group.add_argument(
        "--action-plan", 
        help="Path to existing action plan JSON file"
    )
    
    # Execution mode options
    parser.add_argument(
        "--compile-only", 
        action="store_true",
        help="Only compile workflow to action plan, don't execute"
    )
    parser.add_argument(
        "--execute-only", 
        action="store_true",
        help="Only execute existing action plan, don't compile"
    )
    
    # Output options
    parser.add_argument(
        "--output", 
        help="Path to save compiled action plan JSON"
    )
    parser.add_argument(
        "--save-plan", 
        action="store_true",
        help="Save compiled action plan to timestamped file"
    )
    
    # Browser configuration
    parser.add_argument(
        "--chromedriver-path", 
        help="Path to ChromeDriver executable"
    )
    parser.add_argument(
        "--headless", 
        action="store_true",
        help="Run browser in headless mode"
    )
    parser.add_argument(
        "--user-data-dir", 
        default="user_data",
        help="Chrome user data directory"
    )
    
    # Runtime context
    parser.add_argument(
        "--base-url", 
        help="Base URL for the workflow"
    )
    parser.add_argument(
        "--locale", 
        help="Locale for the workflow (e.g., en-US)"
    )
    parser.add_argument(
        "--password", 
        help="Password to use in workflows"
    )
    
    # Model configuration
    parser.add_argument(
        "--model", 
        default="gpt-4o-mini",
        help="OpenAI model for compilation"
    )
    parser.add_argument(
        "--schema-path", 
        default="schemas/selenium_action_plan_schema.json",
        help="Path to JSON schema file"
    )
    
    # Debug options
    parser.add_argument(
        "--debug", 
        action="store_true",
        help="Enable debug mode"
    )
    parser.add_argument(
        "--verbose", 
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Configure logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    elif args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        
    try:
        # Determine workflow and action plan
        workflow = None
        action_plan = None
        
        if args.workflow:
            workflow = args.workflow
        elif args.workflow_file:
            workflow = load_workflow_from_file(args.workflow_file)
        elif args.action_plan:
            action_plan = load_action_plan_from_file(args.action_plan)
            
        # Create runtime context and secrets
        context = create_runtime_context(args)
        secrets = create_secrets_dict(args)
        
        # Compilation phase
        if workflow and not args.execute_only:
            logger.info("Starting workflow compilation...")
            
            preprocessor = PreprocessorAgent(
                model=args.model,
                schema_path=args.schema_path
            )
            
            action_plan = preprocessor.compile_workflow(
                workflow=workflow,
                context=context
            )
            
            logger.info(f"Workflow compiled successfully. Plan ID: {action_plan.get('planId')}")
            
            # Save action plan if requested
            if args.output:
                preprocessor.save_action_plan(action_plan, args.output)
            elif args.save_plan:
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = f"action_plans/plan_{timestamp}.json"
                preprocessor.save_action_plan(action_plan, output_path)
                
        # Execution phase
        if action_plan and not args.compile_only:
            logger.info("Starting action plan execution...")
            
            # Create GPTSeleniumAgent
            gpt_agent = GPTSeleniumAgent(
                instructions="",  # Not used in this mode
                chromedriver_path=args.chromedriver_path,
                headless=args.headless,
                user_data_dir=args.user_data_dir,
                debug=args.debug
            )
            
            # Create executor
            executor = ActionPlanExecutor(
                gpt_selenium_agent=gpt_agent,
                secrets=secrets
            )
            
            # Execute the plan
            success = executor.execute_action_plan(action_plan)
            
            if success:
                logger.info("Action plan executed successfully!")
            else:
                logger.error("Action plan execution failed!")
                sys.exit(1)
                
        logger.info("Browser Compiler completed successfully!")
        
    except KeyboardInterrupt:
        logger.info("Execution interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
