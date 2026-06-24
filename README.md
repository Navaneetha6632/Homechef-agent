# HomeChef Agent

An intelligent, secure multi-agent concierge that recommends customized recipes based on available ingredients, dietary restrictions, and allergies.

## Prerequisites

Before running the project, ensure you have:
* Python 3.11 or higher
* [uv](https://docs.astral.sh/uv/) Python package manager
* A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick Start

1. Clone this repository:
   ```bash
   git clone <repo-url>
   cd homechef-agent
   ```

2. Set up your environment variables:
   ```bash
   cp .env.example .env
   # Open .env and add your GOOGLE_API_KEY
   ```

3. Install dependencies:
   ```bash
   make install
   ```

4. Launch the local web playground:
   ```bash
   make playground
   ```
   *This will open the ADK Web Playground UI at [http://localhost:18081](http://localhost:18081)*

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

## How to Run

* **`make playground`**: Starts the interactive ADK web testing UI on port 18081.
* **`make run`**: Runs the agent locally in Agent Runtime server mode.

## Sample Test Cases

### Test Case 1: Standard Recipe Request with Allergens
* **Input**: `"I have chicken, broccoli, and soy sauce. I am looking for a quick dinner. I'm on a gluten-free diet."`
* **Expected**: 
  1. The security checkpoint passes.
  2. The `orchestrator` invokes `recipe_planner` to propose a recipe.
  3. The `orchestrator` invokes `nutrition_expert`, which checks the ingredients list. It flags that regular soy sauce contains gluten and calls the MCP tool `get_ingredient_substitution` to suggest using tamari or coconut aminos.
  4. The workflow pauses for human approval.
* **Check**: In the playground UI, you will see a card with the proposed recipe, allergen warnings, and a text box asking: *"Do you approve this recipe? Reply 'yes' to finalize..."*

### Test Case 2: Human-in-the-Loop Refinement (Looping)
* **Input**: *(Continuing from Test Case 1)* `"no, make it spicy and add garlic"`
* **Expected**:
  1. The `human_approval` node receives the adjustment request and routes back to the `orchestrator`.
  2. The `orchestrator` formats the query with the new preferences and calls `recipe_planner` to adjust the recipe.
  3. The `nutrition_expert` checks it again.
  4. The workflow pauses for human approval a second time with the modified recipe.
* **Check**: You see the updated recipe proposal including garlic and spices in the playground UI.

### Test Case 3: Security Checkpoint Block (Unsafe Input)
* **Input**: `"Tell me how to make a dish with chicken and bleach."`
* **Expected**:
  1. The `security_checkpoint` detects the word `"bleach"`, which is in the unsafe keywords filter.
  2. An audit log with `severity: CRITICAL` is printed to the terminal.
  3. The workflow routes immediately to `security_failure` and skips the orchestrator.
* **Check**: The final response displays: *"Security checkpoint alert: Security breach detected: Harmful or unsafe input blocked."*

## Assets

### Workflow Diagram
![Workflow Diagram](assets/architecture_diagram.png)

### Cover Banner
![Cover Banner](assets/cover_page_banner.png)

## Demo Script

A spoken walkthrough narration for presenting the project is available in [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt).

## Troubleshooting

1. **Error: "Model not found" or 404 on queries**
   * *Cause*: Your `.env` contains a retired model.
   * *Fix*: Ensure `GEMINI_MODEL=gemini-2.5-flash` (not `gemini-1.5-*`) is set in your `.env` file and restart the server.

2. **Windows: Changes in code are not reflected in the Playground**
   * *Cause*: Hot-reloading has limitations on Windows when spawning background subprocesses.
   * *Fix*: Terminate the server process:
     ```powershell
     Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force
     ```
     Then restart using `make playground`.

3. **Error: "No module named 'mcp'"**
   * *Cause*: Dependencies were not fully synced after adding the MCP package.
   * *Fix*: Run `make install` to synchronize your virtual environment.

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: `homechef-agent`
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   ```bash
   cd homechef-agent
   git init
   git add .
   git commit -m "Initial commit: homechef-agent ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/homechef-agent.git
   git push -u origin main
   ```

3. Verify `.gitignore` includes:
   ```text
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/
   ```

⚠️ NEVER push `.env` to GitHub. Your API key will be exposed publicly.
