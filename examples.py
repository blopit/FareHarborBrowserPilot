# Created by: gpt-4-turbo
# Last edited: 2024-12-19 15:45:00 UTC by gpt-4-turbo

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

import click
from webdriver_manager.chrome import ChromeDriverManager

from browserpilot.agents.gpt_selenium_agent import GPTSeleniumAgent
# from browserpilot.agents.goal_agent import GoalAgent


# Set up multiple command CLI.
@click.group()
def cli():
    pass


@cli.command()
@click.argument("instructions")
@click.option("--chromedriver_path", default=None, help="chromedriver path (auto-download if not provided)")
@click.option("--model", default="gpt-4o-mini", help="which model?")
@click.option("--memory_folder", default=None, help="Memory folder.")
@click.option("--debug", is_flag=True, help="Enable debugging.")
@click.option("--output", default=None, help="Instruction output file.")
def selenium(instructions, chromedriver_path, model, memory_folder, debug, output):
    # Auto-download ChromeDriver if not provided
    if chromedriver_path is None:
        chromedriver_path = ChromeDriverManager().install()
        if debug:
            print(f"Using ChromeDriver: {chromedriver_path}")
    
    with open(instructions, "r") as instructions:
        agent = GPTSeleniumAgent(
            instructions,
            chromedriver_path,
            instruction_output_file=output,
            model_for_instructions=model,
            memory_folder=memory_folder,
            debug=debug,
            retry=True,
            disable_danger_check=True
        )
        agent.run()

"""🤫
@cli.command()
@click.option("--instructions", default=None, help="Instructions file.")
@click.option("--memory_folder", is_flag=True, help="Enable memory.")
def goal(instructions, memory_folder):
    agent = GoalAgent(
        instructions,
        "./chromedriver",
        memory_folder=memory_folder,
        debug=True,
    )
    agent.run()
"""

if __name__ == "__main__":
    cli()
