# Submission Write-Up: HomeChef Agent

## Problem Statement
In modern households, deciding what to cook daily can be stressful and leads to significant food waste. Furthermore, users with specific dietary restrictions (such as gluten-free or vegan diets) or severe food allergies face high risks when substituting ingredients. A simple recipe suggestion tool often fails to check for compliance, leading to potentially dangerous meals or complex manual checks. 

The **HomeChef Agent** solves this by providing a smart culinary planner that recommends recipes based on whatever ingredients the user has in their fridge, checks the recipe against their allergies/preferences using a dedicated nutritionist agent, automatically suggests safe allergen substitutions, and pauses for human verification before finalizing.

## Solution Architecture

```mermaid
graph TD
    START[START] --> Security[Security Checkpoint]
    Security -- "passed" --> Orchestrator[Orchestrator Agent]
    Security -- "security_breach" --> SecFail[Security Failure Node]
    
    Orchestrator --> Planner[Recipe Planner Sub-Agent]
    Orchestrator --> Nutritionist[Nutrition Expert Sub-Agent]
    
    Planner -.-> MCP[MCP Server Tools]
    Nutritionist -.-> MCP
    
    Orchestrator --> HITL[Human Approval Node]
    HITL -- "adjust" --> Orchestrator
    HITL -- "approved" --> Final[Final Output Node]
    SecFail --> Final
    
    subgraph MCP Server
        MCP
    end
```

## Concepts Used

*   **ADK 2.0 Workflow**: Built using the graph-based Workflow API in [agent.py](file:///c:/Users/navaneetha/OneDrive/Documents/adk%20kaggle/homechef-agent/app/agent.py#L158-L170), implementing clear state transitions.
*   **LlmAgent**: Used for specialized sub-agents (`recipe_planner` and `nutrition_expert`) and the coordinator (`orchestrator`) in [agent.py](file:///c:/Users/navaneetha/OneDrive/Documents/adk%20kaggle/homechef-agent/app/agent.py#L20-L73).
*   **AgentTool**: Employed by the `orchestrator` to delegate sub-tasks to the `recipe_planner` and `nutrition_expert` in [agent.py](file:///c:/Users/navaneetha/OneDrive/Documents/adk%20kaggle/homechef-agent/app/agent.py#L71).
*   **MCP Server**: Designed as a standalone stdio subprocess in [mcp_server.py](file:///c:/Users/navaneetha/OneDrive/Documents/adk%20kaggle/homechef-agent/app/mcp_server.py) to supply culinary-specific tools.
*   **Security Checkpoint**: Implemented as a dedicated node in [agent.py](file:///c:/Users/navaneetha/OneDrive/Documents/adk%20kaggle/homechef-agent/app/agent.py#L75-L127) for sanitization and input validation.
*   **Agents CLI**: Used for project setup, virtual environment synchronization (`uv`), local development, and playground execution.

## Security Design
The security architecture is placed at the very front of the workflow (`security_checkpoint` node) to protect downstream agents and external APIs from exploitation:
1.  **PII Scrubbing**: Uses regular expressions to redact phone numbers and email addresses to protect user privacy.
2.  **Prompt Injection**: Scans for systemic keywords (`ignore previous instructions`, `override`, etc.) to prevent prompt hijacking.
3.  **Toxicity Filter (Domain-Specific)**: Detects dangerous non-food items or harmful chemical keywords (such as `poison`, `bleach`, `cyanide`) and routes them directly to `security_failure` to ensure user physical safety.
4.  **Structured JSON Audit Logs**: Emits standardized logs containing severity warnings (`INFO`, `WARNING`, `CRITICAL`) on every prompt iteration, enabling simple monitoring and audit trails.

## MCP Server Design
The Model Context Protocol (MCP) server runs inside a virtualenv stdio connection and exposes three custom tools:
1.  `get_ingredient_substitution`: Provides precise substitutions for standard ingredients (e.g. replacing gluten-filled soy sauce with tamari, or eggs with applesauce).
2.  `convert_cooking_temp`: Helps convert oven temperatures between Celsius and Fahrenheit.
3.  `get_seasoning_ideas`: Returns characteristic seasonings for specific cuisine profiles.

## HITL Flow
Human-in-the-loop (HITL) is utilized via the `human_approval` node. The chef proposing a recipe is a helper, but the final culinary decision is critical. By yielding a `RequestInput` card, the agent halts and presents the recipe proposal and nutrition analysis to the user. This guarantees the user has checked the recipe steps and allergen suggestions before final execution, and allows them to request tweaks.

## Demo Walkthrough
1.  **User Input**: The user asks for a quick dinner with chicken and soy sauce under a gluten-free constraint.
2.  **Orchestrator reasoning**: The orchestrator triggers `recipe_planner` for a recipe and `nutrition_expert` for allergen analysis. The nutritionist uses MCP tool `get_ingredient_substitution` to suggest gluten-free tamari instead of soy sauce.
3.  **HITL Pause**: The UI shows the proposal. The user reviews and types `"no, make it spicy and add garlic"`.
4.  **Refinement loop**: The agent routes the adjustments back to the orchestrator, which regenerates the proposal accordingly.
5.  **Finalization**: The user replies `"yes"`, and the workflow finishes by printing the final recipe.

## Impact / Value Statement
The **HomeChef Agent** simplifies meal preparation by reducing cognitive load, minimizing food waste, and actively protecting users from allergen exposure. It provides a secure, interactive concierge service that is adaptable to any household, making home cooking safer and more accessible.
