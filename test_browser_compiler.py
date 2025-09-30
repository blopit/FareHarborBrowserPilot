#!/usr/bin/env python3
"""
Test script for the Browser Compiler system.

This script validates the preprocessor agent and action plan executor
without requiring a full browser setup.
"""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

# Add the browserpilot package to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'browserpilot'))

from browserpilot.agents.preprocessor_agent import PreprocessorAgent
from browserpilot.agents.action_plan_executor import ActionPlanExecutor


class TestPreprocessorAgent(unittest.TestCase):
    """Test the preprocessor agent functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.schema_path = "schemas/selenium_action_plan_schema.json"
        
        # Create a mock OpenAI client
        self.mock_client = Mock()
        
    @patch('browserpilot.agents.preprocessor_agent.OpenAI')
    def test_compile_simple_workflow(self, mock_openai):
        """Test compiling a simple workflow."""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps({
            "schemaVersion": "1.0",
            "planId": "test-plan",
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
        })
        
        mock_openai.return_value.chat.completions.create.return_value = mock_response
        
        # Test the preprocessor
        preprocessor = PreprocessorAgent(schema_path=self.schema_path)
        
        workflow = "Go to Google.com"
        result = preprocessor.compile_workflow(workflow)
        
        # Validate result
        self.assertEqual(result["schemaVersion"], "1.0")
        self.assertEqual(result["planId"], "test-plan")
        self.assertEqual(len(result["steps"]), 2)
        self.assertEqual(result["steps"][0]["action"], "goTo")
        
    def test_schema_loading(self):
        """Test that the schema loads correctly."""
        if os.path.exists(self.schema_path):
            preprocessor = PreprocessorAgent(schema_path=self.schema_path)
            self.assertIsNotNone(preprocessor.schema)
            self.assertIn("$schema", preprocessor.schema)
        else:
            self.skipTest("Schema file not found")
            
    def test_json_validation(self):
        """Test JSON validation against schema."""
        if not os.path.exists(self.schema_path):
            self.skipTest("Schema file not found")
            
        preprocessor = PreprocessorAgent(schema_path=self.schema_path)
        
        # Valid JSON
        valid_json = {
            "schemaVersion": "1.0",
            "planId": "test-plan",
            "steps": [
                {
                    "id": "s01",
                    "action": "goTo",
                    "url": "https://google.com"
                }
            ]
        }
        
        self.assertTrue(preprocessor._validate_json(valid_json))
        
        # Invalid JSON (missing required field)
        invalid_json = {
            "schemaVersion": "1.0",
            "steps": []  # Missing planId
        }
        
        self.assertFalse(preprocessor._validate_json(invalid_json))


class TestActionPlanExecutor(unittest.TestCase):
    """Test the action plan executor functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create mock GPTSeleniumAgent and WebDriver
        self.mock_agent = Mock()
        self.mock_driver = Mock()
        self.mock_agent.driver = self.mock_driver
        
        self.executor = ActionPlanExecutor(
            gpt_selenium_agent=self.mock_agent,
            secrets={"PASSWORD": "test123"}
        )
        
    def test_resolve_input_value_literal(self):
        """Test resolving literal input values."""
        input_value = {"literal": "hello world"}
        result = self.executor._resolve_input_value(input_value)
        self.assertEqual(result, "hello world")
        
    def test_resolve_input_value_secret(self):
        """Test resolving secret input values."""
        input_value = {"secretRef": "PASSWORD"}
        result = self.executor._resolve_input_value(input_value)
        self.assertEqual(result, "test123")
        
    def test_resolve_input_value_missing_secret(self):
        """Test error handling for missing secrets."""
        input_value = {"secretRef": "MISSING_SECRET"}
        with self.assertRaises(ValueError):
            self.executor._resolve_input_value(input_value)
            
    def test_action_go_to(self):
        """Test the goTo action."""
        step = {
            "id": "s01",
            "action": "goTo",
            "url": "https://example.com"
        }
        
        result = self.executor._action_go_to(step)
        
        self.assertTrue(result)
        self.mock_driver.get.assert_called_once_with("https://example.com")
        
    def test_action_wait(self):
        """Test the wait action."""
        step = {
            "id": "s01",
            "action": "wait",
            "durationMs": 1000
        }
        
        with patch('time.sleep') as mock_sleep:
            result = self.executor._action_wait(step)
            
        self.assertTrue(result)
        mock_sleep.assert_called_once_with(1.0)


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete system."""
    
    def test_example_workflow_compilation(self):
        """Test compiling the example workflow."""
        workflow_file = "examples/google_wikipedia_workflow.txt"
        
        if os.path.exists(workflow_file):
            with open(workflow_file, 'r') as f:
                workflow = f.read()
                
            # This would require a real OpenAI API key, so we'll just validate the workflow format
            self.assertIn("Google.com", workflow)
            self.assertIn("textarea", workflow)
            self.assertIn("Wikipedia", workflow)
        else:
            self.skipTest("Example workflow file not found")
            
    def test_schema_file_exists(self):
        """Test that the schema file exists and is valid JSON."""
        schema_path = "schemas/selenium_action_plan_schema.json"
        
        if os.path.exists(schema_path):
            with open(schema_path, 'r') as f:
                schema = json.load(f)
                
            self.assertIn("$schema", schema)
            self.assertIn("properties", schema)
            self.assertIn("steps", schema["properties"])
        else:
            self.skipTest("Schema file not found")


def run_validation_tests():
    """Run validation tests without requiring external dependencies."""
    print("Running Browser Compiler validation tests...")
    
    # Test 1: Check file structure
    print("\n1. Checking file structure...")
    required_files = [
        "browser_compiler.py",
        "browserpilot/agents/preprocessor_agent.py",
        "browserpilot/agents/action_plan_executor.py",
        "schemas/selenium_action_plan_schema.json",
        "examples/google_wikipedia_workflow.txt",
        "README_BROWSER_COMPILER.md"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
            
    if missing_files:
        print(f"❌ Missing files: {missing_files}")
        return False
    else:
        print("✅ All required files present")
        
    # Test 2: Validate JSON schema
    print("\n2. Validating JSON schema...")
    try:
        with open("schemas/selenium_action_plan_schema.json", 'r') as f:
            schema = json.load(f)
        print("✅ JSON schema is valid")
    except Exception as e:
        print(f"❌ JSON schema error: {e}")
        return False
        
    # Test 3: Check Python imports
    print("\n3. Checking Python imports...")
    try:
        from browserpilot.agents.preprocessor_agent import PreprocessorAgent
        from browserpilot.agents.action_plan_executor import ActionPlanExecutor
        print("✅ Python imports successful")
    except Exception as e:
        print(f"❌ Import error: {e}")
        return False
        
    print("\n✅ All validation tests passed!")
    print("\nTo run the full system:")
    print("1. Install dependencies: pip install -r requirements_compiler.txt")
    print("2. Set OpenAI API key: export OPENAI_API_KEY='your-key'")
    print("3. Run: python browser_compiler.py --workflow-file examples/google_wikipedia_workflow.txt --chromedriver-path /path/to/chromedriver")
    
    return True


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--validate":
        # Run validation tests
        success = run_validation_tests()
        sys.exit(0 if success else 1)
    else:
        # Run unit tests
        unittest.main()
