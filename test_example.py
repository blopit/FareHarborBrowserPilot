# Created by: gpt-4-turbo
# Last edited: 2024-12-19 15:45:00 UTC by gpt-4-turbo

import os
from dotenv import load_dotenv
from webdriver_manager.chrome import ChromeDriverManager
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

# Load environment variables from .env file
load_dotenv()

def test_chromedriver():
    """Test if ChromeDriver can be downloaded and used"""
    try:
        # Download and setup ChromeDriver
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
        
        # Test basic functionality
        driver.get("https://www.google.com")
        print("✅ ChromeDriver test successful!")
        print(f"Page title: {driver.title}")
        
        driver.quit()
        return True
    except Exception as e:
        print(f"❌ ChromeDriver test failed: {e}")
        return False

if __name__ == "__main__":
    test_chromedriver()


