"""Action Plan Executor for structured Selenium workflows."""
import json
import time
import logging
from typing import Dict, Any, Optional, List
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from .gpt_selenium_agent import GPTSeleniumAgent

logger = logging.getLogger(__name__)

# Mapping from schema selector types to Selenium By types
SELECTOR_TYPE_MAP = {
    "css": By.CSS_SELECTOR,
    "xpath": By.XPATH,
    "id": By.ID,
    "name": By.NAME,
    "link_text": By.LINK_TEXT,
    "partial_link_text": By.PARTIAL_LINK_TEXT,
    "tag_name": By.TAG_NAME,
    "class_name": By.CLASS_NAME,
}

# Mapping from schema keys to Selenium Keys
KEY_MAP = {
    "ENTER": Keys.ENTER,
    "RETURN": Keys.RETURN,
    "TAB": Keys.TAB,
    "ESCAPE": Keys.ESCAPE,
    "BACKSPACE": Keys.BACKSPACE,
    "DELETE": Keys.DELETE,
    "SPACE": Keys.SPACE,
    "ARROW_UP": Keys.ARROW_UP,
    "ARROW_DOWN": Keys.ARROW_DOWN,
    "ARROW_LEFT": Keys.ARROW_LEFT,
    "ARROW_RIGHT": Keys.ARROW_RIGHT,
    "HOME": Keys.HOME,
    "END": Keys.END,
    "PAGE_UP": Keys.PAGE_UP,
    "PAGE_DOWN": Keys.PAGE_DOWN,
    "CTRL": Keys.CONTROL,
    "ALT": Keys.ALT,
    "SHIFT": Keys.SHIFT,
    "META": Keys.META,
}


class ActionPlanExecutor:
    """Executes structured Selenium Action Plans using GPTSeleniumAgent."""
    
    def __init__(
        self,
        gpt_selenium_agent: GPTSeleniumAgent,
        secrets: Optional[Dict[str, str]] = None
    ):
        """Initialize the executor.
        
        Args:
            gpt_selenium_agent: Configured GPTSeleniumAgent instance
            secrets: Dictionary of secret values (e.g., passwords)
        """
        self.agent = gpt_selenium_agent
        self.driver = gpt_selenium_agent.driver
        self.secrets = secrets or {}
        self.variables = {}
        
    def execute_action_plan(self, action_plan: Dict[str, Any]) -> bool:
        """Execute a complete action plan.
        
        Args:
            action_plan: Validated action plan JSON
            
        Returns:
            True if execution completed successfully, False otherwise
        """
        try:
            # Extract metadata and variables
            self.variables.update(action_plan.get("variables", {}))
            
            # Get error policy
            error_policy = action_plan.get("onError", {}).get("policy", "abort")
            
            # Execute each step
            for step in action_plan["steps"]:
                try:
                    success = self._execute_step(step)
                    if not success and error_policy == "abort":
                        logger.error(f"Step {step['id']} failed, aborting execution")
                        return False
                    elif not success:
                        logger.warning(f"Step {step['id']} failed, continuing execution")
                        
                except Exception as e:
                    logger.error(f"Error executing step {step['id']}: {e}")
                    if error_policy == "abort":
                        return False
                        
            logger.info("Action plan execution completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error executing action plan: {e}")
            return False
            
    def _execute_step(self, step: Dict[str, Any]) -> bool:
        """Execute a single step.
        
        Args:
            step: Step definition from action plan
            
        Returns:
            True if step executed successfully, False otherwise
        """
        action = step["action"]
        step_id = step["id"]
        
        logger.info(f"Executing step {step_id}: {action}")
        
        try:
            # Handle retry logic
            max_attempts = 1
            interval_ms = 0
            
            if "retry" in step:
                max_attempts = step["retry"]["maxAttempts"]
                interval_ms = step["retry"]["intervalMs"]
                
            for attempt in range(max_attempts):
                try:
                    if attempt > 0:
                        time.sleep(interval_ms / 1000.0)
                        logger.info(f"Retrying step {step_id}, attempt {attempt + 1}")
                        
                    success = self._execute_action(action, step)
                    if success:
                        return True
                        
                except Exception as e:
                    if attempt == max_attempts - 1:
                        raise
                    logger.warning(f"Step {step_id} attempt {attempt + 1} failed: {e}")
                    
            return False
            
        except Exception as e:
            logger.error(f"Error in step {step_id}: {e}")
            return False
            
    def _execute_action(self, action: str, step: Dict[str, Any]) -> bool:
        """Execute a specific action.
        
        Args:
            action: Action type
            step: Complete step definition
            
        Returns:
            True if action executed successfully, False otherwise
        """
        if action == "goTo":
            return self._action_go_to(step)
        elif action == "wait":
            return self._action_wait(step)
        elif action == "waitFor":
            return self._action_wait_for(step)
        elif action == "click":
            return self._action_click(step)
        elif action == "type":
            return self._action_type(step)
        elif action == "pressKeys":
            return self._action_press_keys(step)
        elif action == "hover":
            return self._action_hover(step)
        elif action == "scroll":
            return self._action_scroll(step)
        elif action == "selectOption":
            return self._action_select_option(step)
        elif action == "switchToFrame":
            return self._action_switch_to_frame(step)
        elif action == "switchToDefaultContent":
            return self._action_switch_to_default_content(step)
        elif action == "switchToWindow":
            return self._action_switch_to_window(step)
        elif action == "screenshot":
            return self._action_screenshot(step)
        elif action == "assert":
            return self._action_assert(step)
        else:
            logger.error(f"Unknown action: {action}")
            return False
            
    def _find_element(self, query: Dict[str, Any]):
        """Find element using query specification."""
        selector = query["selector"]
        by = SELECTOR_TYPE_MAP[selector["by"]]
        value = selector["value"]
        
        # Find all matching elements
        elements = self.driver.find_elements(by, value)
        
        # Filter by visibility if specified
        if query.get("visibleOnly", False):
            elements = [el for el in elements if el.is_displayed()]
            
        # Filter by text content if specified
        if "textContains" in query:
            text_filter = query["textContains"]
            elements = [el for el in elements if text_filter in el.text]
            
        # Filter by href if specified
        if "hrefContains" in query:
            href_filter = query["hrefContains"]
            elements = [el for el in elements if href_filter in el.get_attribute("href")]
            
        # Select nth element if specified
        if "nth" in query:
            nth = query["nth"]
            if nth < len(elements):
                return elements[nth]
            else:
                raise NoSuchElementException(f"Element at index {nth} not found")
                
        # Return first element if found
        if elements:
            return elements[0]
        else:
            raise NoSuchElementException(f"No element found for query: {query}")
            
    def _resolve_input_value(self, input_value: Dict[str, Any]) -> str:
        """Resolve input value (literal or secret reference)."""
        if "literal" in input_value:
            return input_value["literal"]
        elif "secretRef" in input_value:
            secret_name = input_value["secretRef"]
            if secret_name in self.secrets:
                return self.secrets[secret_name]
            else:
                raise ValueError(f"Secret not found: {secret_name}")
        else:
            raise ValueError(f"Invalid input value: {input_value}")
            
    def _action_go_to(self, step: Dict[str, Any]) -> bool:
        """Execute goTo action."""
        url = step["url"]
        self.driver.get(url)
        return True
        
    def _action_wait(self, step: Dict[str, Any]) -> bool:
        """Execute wait action."""
        duration_ms = step["durationMs"]
        time.sleep(duration_ms / 1000.0)
        return True

    def _action_wait_for(self, step: Dict[str, Any]) -> bool:
        """Execute waitFor action."""
        condition = step["condition"]
        condition_type = condition["type"]
        timeout_ms = condition["timeoutMs"]
        timeout_sec = timeout_ms / 1000.0

        wait = WebDriverWait(self.driver, timeout_sec)

        try:
            if condition_type == "documentReady":
                wait.until(lambda driver: driver.execute_script("return document.readyState") == "complete")
            elif condition_type == "networkIdle":
                # Wait for network to be idle (simplified implementation)
                time.sleep(1)  # Basic implementation
            elif condition_type == "elementPresent":
                target = condition["target"]
                selector = target["selector"]
                by = SELECTOR_TYPE_MAP[selector["by"]]
                value = selector["value"]
                wait.until(EC.presence_of_element_located((by, value)))
            elif condition_type == "elementVisible":
                target = condition["target"]
                element = self._find_element(target)
                wait.until(EC.visibility_of(element))
            elif condition_type == "elementClickable":
                target = condition["target"]
                element = self._find_element(target)
                wait.until(EC.element_to_be_clickable(element))
            elif condition_type == "textPresent":
                target = condition["target"]
                text = condition["text"]
                selector = target["selector"]
                by = SELECTOR_TYPE_MAP[selector["by"]]
                value = selector["value"]
                wait.until(EC.text_to_be_present_in_element((by, value), text))
            elif condition_type == "urlContains":
                text = condition.get("text", "")
                wait.until(EC.url_contains(text))
            elif condition_type == "titleContains":
                text = condition.get("text", "")
                wait.until(EC.title_contains(text))
            else:
                logger.error(f"Unknown wait condition: {condition_type}")
                return False

            return True

        except TimeoutException:
            logger.error(f"Wait condition timeout: {condition_type}")
            return False

    def _action_click(self, step: Dict[str, Any]) -> bool:
        """Execute click action."""
        target = step["target"]
        button = step.get("button", "left")

        element = self._find_element(target)

        if button == "left":
            element.click()
        elif button == "right":
            ActionChains(self.driver).context_click(element).perform()
        elif button == "middle":
            ActionChains(self.driver).click(element).perform()  # Middle click not directly supported
        else:
            logger.error(f"Unknown button type: {button}")
            return False

        return True

    def _action_type(self, step: Dict[str, Any]) -> bool:
        """Execute type action."""
        target = step["target"]
        text_input = step["text"]

        element = self._find_element(target)
        text = self._resolve_input_value(text_input)

        element.clear()
        element.send_keys(text)
        return True

    def _action_press_keys(self, step: Dict[str, Any]) -> bool:
        """Execute pressKeys action."""
        target = step["target"]
        keys = step["keys"]

        element = self._find_element(target)

        for key in keys:
            if key in KEY_MAP:
                element.send_keys(KEY_MAP[key])
            else:
                logger.error(f"Unknown key: {key}")
                return False

        return True

    def _action_hover(self, step: Dict[str, Any]) -> bool:
        """Execute hover action."""
        target = step["target"]
        element = self._find_element(target)

        ActionChains(self.driver).move_to_element(element).perform()
        return True

    def _action_scroll(self, step: Dict[str, Any]) -> bool:
        """Execute scroll action."""
        target = step["target"]
        scroll_type = step.get("scroll", "intoView")

        element = self._find_element(target)

        if scroll_type == "intoView":
            self.driver.execute_script("arguments[0].scrollIntoView();", element)
        elif scroll_type == "toTop":
            self.driver.execute_script("window.scrollTo(0, 0);")
        elif scroll_type == "toBottom":
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        else:
            logger.error(f"Unknown scroll type: {scroll_type}")
            return False

        return True

    def _action_select_option(self, step: Dict[str, Any]) -> bool:
        """Execute selectOption action."""
        target = step["target"]
        option = step["option"]

        element = self._find_element(target)
        select = Select(element)

        option_by = option["by"]
        if option_by == "value":
            select.select_by_value(option["value"])
        elif option_by == "text":
            select.select_by_visible_text(option["value"])
        elif option_by == "index":
            select.select_by_index(option["index"])
        else:
            logger.error(f"Unknown option selection method: {option_by}")
            return False

        return True

    def _action_switch_to_frame(self, step: Dict[str, Any]) -> bool:
        """Execute switchToFrame action."""
        frame = step["frame"]
        frame_element = self._find_element(frame)
        self.driver.switch_to.frame(frame_element)
        return True

    def _action_switch_to_default_content(self, step: Dict[str, Any]) -> bool:
        """Execute switchToDefaultContent action."""
        _ = step  # Unused parameter
        self.driver.switch_to.default_content()
        return True

    def _action_switch_to_window(self, step: Dict[str, Any]) -> bool:
        """Execute switchToWindow action."""
        window = step["window"]

        if window == "current":
            # Stay on current window
            pass
        elif window == "newest":
            # Switch to the newest window
            all_windows = self.driver.window_handles
            if len(all_windows) > 1:
                self.driver.switch_to.window(all_windows[-1])
            else:
                logger.warning("No new window found")
                return False
        else:
            logger.error(f"Unknown window target: {window}")
            return False

        return True

    def _action_screenshot(self, step: Dict[str, Any]) -> bool:
        """Execute screenshot action."""
        screenshot_config = step["screenshot"]
        path = screenshot_config["path"]
        full_page = screenshot_config.get("fullPage", False)

        if full_page:
            # Get full page screenshot (simplified implementation)
            self.driver.save_screenshot(path)
        else:
            self.driver.save_screenshot(path)

        return True

    def _action_assert(self, step: Dict[str, Any]) -> bool:
        """Execute assert action."""
        assert_condition = step["assert"]
        condition_type = assert_condition["type"]

        try:
            if condition_type == "elementCountGte":
                target = assert_condition["target"]
                count = assert_condition["count"]
                elements = self.driver.find_elements(
                    SELECTOR_TYPE_MAP[target["selector"]["by"]],
                    target["selector"]["value"]
                )
                return len(elements) >= count

            elif condition_type == "urlContains":
                text = assert_condition.get("text", "")
                return text in self.driver.current_url

            elif condition_type == "titleContains":
                text = assert_condition.get("text", "")
                return text in self.driver.title

            elif condition_type == "textPresent":
                target = assert_condition["target"]
                text = assert_condition["text"]
                element = self._find_element(target)
                return text in element.text

            else:
                logger.error(f"Unknown assert condition: {condition_type}")
                return False

        except Exception as e:
            logger.error(f"Assert condition failed: {e}")
            return False
