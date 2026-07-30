# BPMN Consultant Assistant

This project explores how LangGraph can support consultants during BPMN process discovery.

The goal is to turn rough interview notes into a structured BPMN-ready brief, review whether the process contains enough modeling information, and keep a revision history of the generated briefs and feedback.

The project is designed as a small consultant workspace, not a generic chatbot. A simple Streamlit interface will sit on top of the workflow so a consultant can collect process notes, run the BPMN readiness review, and inspect the output in one place.

## Use Case

During a process discovery session, a consultant often receives informal notes such as:

```text
The customer sends an order. Sales checks it. If something is missing, the customer is contacted.
Otherwise the warehouse prepares the items, ships the order, and finance sends the invoice.
```

Before this can become a BPMN diagram, the information needs to be organized:

- who participates in the process
- where the process starts and ends
- which tasks happen in sequence
- where decisions or gateways are needed
- which exceptions or alternative paths exist
- which information is still missing

This workflow helps structure those notes into a BPMN-oriented brief and reviews whether the brief is ready for modeling.

## Planned User Experience

The Streamlit app will work as a lightweight BPMN consultant workspace:

```text
Left panel
- process discovery chat / notes input
- session id
- max review iterations
- run button

Right panel
- BPMN-ready brief
- readiness status
- readiness score
- missing information
- reviewer feedback
- brief and feedback history
```

The chat is used to collect and refine raw process notes. The LangGraph workflow is responsible for generating the structured brief, reviewing BPMN readiness, and revising the brief when important modeling information is missing.

## Workflow

```text
raw_process_notes
        |
        v
draft_bpmn_brief
        |
        v
review_bpmn_readiness
        |
        +-- approved -> END
        |
        +-- revise --> revise_bpmn_brief
                         |
                         v
                  review_bpmn_readiness
```

The workflow stops when the BPMN brief is approved or when the maximum number of review iterations is reached.

## BPMN Brief Output

The generated brief should contain:

- process name
- process objective
- scope
- pools / participants
- lanes / roles
- start event
- end event
- tasks
- gateways / decision logic
- exceptions or alternative paths
- inputs and outputs
- open questions
- BPMN modeling notes

## Engineering Building Blocks

This project focuses on a few practical AI engineering patterns:

- LangGraph state management
- Pydantic structured outputs
- LLM-as-reviewer evaluation
- conditional routing
- iterative revision loops
- checkpointing and persistence
- state history for review and debugging
- Streamlit interface over a workflow backend

## Persistence

Each process discovery session can use a `thread_id`.

The workflow state can keep:

- the latest BPMN brief
- the latest readiness review
- all previous brief versions
- all previous reviewer feedback
- the current iteration count

This makes the workflow inspectable and useful for consultant-style revision history.

## Project Structure

```text
.
|-- bpmn_readiness_workflow.py
|-- ui.py
|-- display.ipynb
|-- .env.example
|-- .gitignore
|-- pyproject.toml
|-- README.md
`-- uv.lock
```

## Setup

Install dependencies:

```bash
uv sync
```

Create a local `.env` file:

```powershell
Copy-Item .env.example .env
```

Then add your OpenAI API key:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

Run the Streamlit interface:

```bash
uv run streamlit run ui.py
```

## CV Description

Built a BPMN consultant assistant using LangGraph and Streamlit to transform rough process discovery notes into structured BPMN-ready briefs, evaluate missing modeling information with Pydantic structured outputs, and persist revision history through checkpointed workflow state.
