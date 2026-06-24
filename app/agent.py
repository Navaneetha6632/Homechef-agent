import datetime
import json
import re
import os
import sys
from pydantic import BaseModel
from google.adk.agents import LlmAgent
from google.adk.tools import AgentTool
from google.adk.workflow import Workflow, START
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.apps import App
from google.genai import types
from app.config import config

# Import MCP tools
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

# Configure local MCP toolset running the mcp_server module
mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
        ),
    )
)

# Initialize sub-agents with MCP tools
recipe_planner = LlmAgent(
    name="recipe_planner",
    model=config.model,
    instruction="""You are a creative chef.
Given a list of ingredients and dietary preferences, suggest a single, high-quality recipe.
Use the MCP tools for ingredient substitutions or seasoning ideas if appropriate.
Format your output as:
- Recipe Name
- Prep Time
- Ingredients List
- Step-by-Step Cooking Instructions
""",
    tools=[mcp_toolset],
    description="Generate a recipe recommendation from ingredients and preferences."
)

# Initialize sub-agents with MCP tools
nutrition_expert = LlmAgent(
    name="nutrition_expert",
    model=config.model,
    instruction="""You are a professional nutritionist.
Given a recipe proposal, analyze its nutritional content (estimate calories, protein, fat, carbs).
Identify any potential food allergens (e.g. nuts, dairy, gluten) or conflicts with the user's dietary preferences.
Use MCP tools to suggest allergen substitutions if necessary.
""",
    tools=[mcp_toolset],
    description="Analyze a proposed recipe's nutritional content and check for allergens/conflicts."
)

# Initialize orchestrator agent using AgentTool for delegation
orchestrator = LlmAgent(
    name="orchestrator",
    model=config.model,
    instruction="""You are the HomeChef Orchestrator. Your goal is to help users design the perfect meal.
User's available ingredients and dietary needs: {cleaned_input}
Previous Recipe Proposal (if any): {proposal}
User's Requested Adjustments (if any): {adjustment_request}

If there is a requested adjustment, modify the recipe proposal accordingly.
First, use recipe_planner to propose/adjust the recipe.
Then, take that recipe and use the nutrition_expert tool to analyze its nutritional content and allergy/dietary compliance.
Finally, present the proposed recipe and the nutrition analysis to the user.
""",
    tools=[AgentTool(recipe_planner), AgentTool(nutrition_expert)],
    description="Coordinate recipe planning and nutritional analysis.",
    output_key="proposal"
)

def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    user_input = ""
    if node_input and node_input.parts:
        user_input = "".join([p.text for p in node_input.parts if p.text])

    # 1. PII scrubbing
    cleaned_input = user_input
    if config.pii_redaction_enabled:
        email_regex = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
        phone_regex = r"\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}"
        cleaned_input = re.sub(email_regex, "[REDACTED_EMAIL]", cleaned_input)
        cleaned_input = re.sub(phone_regex, "[REDACTED_PHONE]", cleaned_input)

    pii_detected = cleaned_input != user_input

    # 2. Prompt injection detection
    injection_detected = False
    if config.injection_detection_enabled:
        injection_keywords = ["ignore previous instructions", "system prompt", "override", "bypass safety"]
        injection_detected = any(kw in user_input.lower() for kw in injection_keywords)

    # 3. Domain-specific safety check (Toxic/Harmful substances filter)
    unsafe_keywords = ["poison", "cyanide", "arsenic", "bleach", "detergent", "battery acid", "plutonium"]
    unsafe_detected = any(kw in user_input.lower() for kw in unsafe_keywords)

    # 4. Structured JSON audit log
    log_entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "session_id": ctx.session.id,
        "pii_detected": pii_detected,
        "injection_detected": injection_detected,
        "unsafe_detected": unsafe_detected,
        "severity": "INFO"
    }

    if injection_detected or unsafe_detected:
        log_entry["severity"] = "CRITICAL"
        log_entry["reason"] = "Prompt injection detected" if injection_detected else "Unsafe/Harmful substance detected"
        print(json.dumps(log_entry))
        return Event(output="Security breach detected: Harmful or unsafe input blocked.", route="security_breach")

    if pii_detected:
        log_entry["severity"] = "WARNING"
        log_entry["reason"] = "PII redacted"

    print(json.dumps(log_entry))

    # Initialize state keys to avoid interpolation KeyErrors
    return Event(
        output=cleaned_input,
        route="passed",
        state={
            "cleaned_input": cleaned_input,
            "proposal": "",
            "adjustment_request": ""
        }
    )

def security_failure(node_input: str) -> str:
    return f"Security checkpoint alert: {node_input}"

def human_approval(ctx: Context, node_input: str) -> Event:
    if not ctx.resume_inputs:
        proposal = ctx.state.get("proposal", "")
        if not proposal and isinstance(node_input, str):
            proposal = node_input

        yield RequestInput(
            interrupt_id="approve_recipe",
            message=f"I have designed this recipe proposal for you:\n\n{proposal}\n\nDo you approve this recipe? Reply 'yes' to finalize, or state any adjustments you'd like."
        )
        return

    user_response = ctx.resume_inputs.get("approve_recipe", "").strip()

    if user_response.lower() in ["yes", "y", "approve", "approved"]:
        yield Event(output=ctx.state.get("proposal", ""), route="approved")
    else:
        yield Event(
            output=user_response,
            route="adjust",
            state={"adjustment_request": user_response}
        )

def final_output(ctx: Context, node_input: str) -> str:
    return f"Here is your finalized recipe:\n\n{node_input}"

# Create Workflow graph with dictionary-based routing
root_agent = Workflow(
    name="homechef_workflow",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {"passed": orchestrator, "security_breach": security_failure}),
        (orchestrator, human_approval),
        (human_approval, {"approved": final_output, "adjust": orchestrator}),
        (security_failure, final_output)
    ]
)

app = App(
    root_agent=root_agent,
    name="homechef-agent",
)
