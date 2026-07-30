# BPMN Consultant Assistant

AI assistant for BPMN process discovery, built with LangGraph, OpenAI, Pydantic, and Streamlit.

The app turns rough process notes into a structured BPMN-ready brief, reviews whether the process is complete enough to model, classifies missing information, and iterates on the brief until it is approved or the configured review limit is reached.

## Why This Project Exists

Business process discovery often starts from informal notes:

```text
The customer sends an order. Sales checks it. If something is missing, the customer is contacted.
Otherwise the warehouse prepares the items, ships the order, and finance sends the invoice.
```

Before a consultant can model this as BPMN, the notes need to be organized into modeling decisions:

- process scope
- pools and participants
- lanes and internal roles
- start and end events
- task sequence
- gateways and branch conditions
- exceptions and alternative paths
- inputs, outputs, and open questions

This project automates that first readiness pass while keeping the result inspectable.

## What It Does

- Generates a BPMN-oriented process brief from unstructured discovery notes.
- Reviews the brief with a structured LLM evaluator.
- Scores readiness from `0` to `10`.
- Separates base model readiness from extended or optional process paths.
- Classifies missing information as `blocking`, `non_blocking`, or `optional_extension`.
- Flags BPMN modeling issues such as unclear gateways, incomplete branches, missing end events, participant modeling problems, and unconfirmed modeled paths.
- Revises the brief through a LangGraph loop until approval or max iterations.
- Exposes the workflow through a Streamlit chat-style interface.
- Keeps in-memory state and history per `thread_id` using a LangGraph checkpointer.

## Architecture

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

The workflow is implemented in [bpmn_readiness_workflow.py](./bpmn_readiness_workflow.py):

- `draft_bpmn_brief`: creates the first structured BPMN brief.
- `review_bpmn_readiness`: uses a Pydantic schema to produce a structured readiness review.
- `revise_bpmn_brief`: improves the brief using reviewer feedback without inventing missing facts.
- `route_review`: decides whether to stop or continue the revision loop.

The Streamlit interface is implemented in [ui.py](./ui.py). It collects process notes through chat input, streams workflow updates, and displays the final brief, readiness score, model scope assessment, classified missing information, and issue sections.

## Readiness Review Design

The reviewer does more than return a generic approval message. It produces a typed assessment that separates business readiness from BPMN modeling correctness.

The review is structured around four questions:

1. Can the core process be modeled now?
2. Which information is still missing?
3. Are optional or extended paths confirmed enough to include?
4. Are there BPMN-specific problems that would produce an incorrect diagram?

To answer these questions, the workflow tracks:

- Overall readiness through `review_status`, `readiness_score`, and reviewer `feedback`.
- Core diagram feasibility through `base_model_status` and `base_model_score`.
- Optional or advanced path feasibility through `extended_model_status`, `extended_model_score`, and `recommended_scope`.
- Client clarification needs through `missing_information` and `missing_information_items`.
- Assumption control through `unconfirmed_modeled_paths`, so the model does not silently turn open questions into process facts.
- BPMN correctness through issue categories for gateway coverage, branch completion, end events, participant modeling, external participant scope, semantic violations, and consistency problems.

This structure makes the LLM output usable as an evaluation layer: the Streamlit app can display specific weaknesses, the workflow can decide whether to revise or stop, and a consultant can see exactly what must be clarified before creating a BPMN diagram.

## Tech Stack

- Python 3.14
- LangGraph
- LangChain OpenAI
- OpenAI models
- Pydantic
- Streamlit
- uv
- Jupyter notebook for graph visualization

## Project Structure

```text
.
|-- bpmn_readiness_workflow.py   # LangGraph workflow and typed review schema
|-- ui.py                        # Streamlit interface
|-- display.ipynb                # Notebook for visualizing the workflow graph
|-- .env.example                 # Environment variable template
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

Add your OpenAI API key:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

Run the Streamlit app:

```bash
uv run streamlit run ui.py
```

## Usage

1. Start the Streamlit app.
2. Enter a `Session ID` in the sidebar.
3. Choose the maximum number of review iterations.
4. Add rough process discovery notes in the chat input.
5. Review the generated BPMN brief, readiness score, model scope assessment, and missing information.

## Example Input

```text
The customer submits a refund request. Support checks if the order exists.
If the order is eligible, finance approves the refund and the customer is notified.
If information is missing, support asks the customer for clarification.
```

## Current Limitations

- State is stored in memory, so history is reset when the app process restarts.
- The app produces BPMN-ready briefs and readiness reviews, not BPMN XML diagrams.
- Review quality depends on the input notes and the configured OpenAI model.

## Portfolio Summary

Built an AI BPMN consultant assistant that transforms unstructured process discovery notes into structured, model-ready BPMN briefs, evaluates modeling readiness with a typed LLM reviewer, and preserves revision history through an iterative LangGraph workflow exposed in Streamlit.
