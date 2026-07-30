import operator
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

#caricamento variabili d'ambiente e inizializzazione modello
load_dotenv()


#creazione stato
class BPMNState(TypedDict):
    raw_notes: str
    iteration: int
    max_iterations: int
    bpmn_brief: str
    review_status: Literal["approved", "revise"]
    readiness_score: int
    feedback: str
    base_model_status: Literal["approved", "revise"]
    base_model_score: int
    extended_model_status: Literal["approved", "revise", "not_applicable"]
    extended_model_score: int
    recommended_scope: Literal["base_model_only", "extended_model", "needs_clarification"]
    missing_information: list[str]
    missing_information_items: list[dict]
    unconfirmed_modeled_paths: list[str]
    brief_history: Annotated[list[str], operator.add]
    review_history: Annotated[list[str], operator.add]
    bpmn_semantic_violations: list[str]
    gateway_coverage_issues: list[str]
    branch_completion_issues: list[str]
    end_event_issues: list[str]
    consistency_issues: list[str]
    participant_modeling_issues: list[str]
    external_participant_scope_issues: list[str]



#per output strutturato

class MissingInformationItem(BaseModel):
    question: str = Field(
        description="Specific clarification question to ask the client.")

    severity: Literal["blocking", "non_blocking", "optional_extension"] = Field(
        description="Whether this missing information blocks the base model, adds useful detail, or belongs to an optional extension.")

    affects_base_model: bool = Field(
        description="True if the missing information prevents a coherent base BPMN model.")

    related_bpmn_element: str = Field(
        description="The BPMN element or modeling area affected by this missing information.")

    reason: str = Field(
        description="Why this information matters for BPMN modeling.")


class BPMNReadinessReview(BaseModel):
    review_status: Literal["approved", "revise"] = Field(
        description="Whether the brief is ready for BPMN modeling or needs revision.")

    readiness_score: int = Field(
        ge=0,
        le=10,
        description="Overall BPMN readiness score.")

    feedback: str = Field(
        description="Short overall explanation of the review.")

    base_model_status: Literal["approved", "revise"] = Field(
        description="Whether the core process can be modeled as an initial BPMN diagram without optional extensions.")

    base_model_score: int = Field(
        ge=0,
        le=10,
        description="Readiness score for the core/base BPMN model.")

    extended_model_status: Literal["approved", "revise", "not_applicable"] = Field(
        description="Whether optional or advanced paths are ready for modeling, if such paths are present.")

    extended_model_score: int = Field(
        ge=0,
        le=10,
        description="Readiness score for optional or extended process paths.")

    recommended_scope: Literal["base_model_only", "extended_model", "needs_clarification"] = Field(
        description="Recommended modeling scope based on what is confirmed versus hypothetical.")

    missing_information: list[str] = Field(
        description="Information that must be clarified with the client before modeling.")

    missing_information_items: list[MissingInformationItem] = Field(
        description="Missing information classified as blocking, non-blocking, or optional extension.")

    unconfirmed_modeled_paths: list[str] = Field(
        description="Paths or activities included in the brief even though they are only hypothetical, unconfirmed, or listed as open questions.")

    bpmn_semantic_violations: list[str] = Field(
        description="Formal BPMN notation violations, such as using Message Flow between lanes inside the same pool.")

    gateway_coverage_issues: list[str] = Field(
        description="Gateway branches, decision outcomes, or conditions that are missing, unclear, or incomplete.")

    branch_completion_issues: list[str] = Field(
        description="Branches or alternative paths that do not clearly continue, rejoin the main flow, or reach an end event.")

    end_event_issues: list[str] = Field(
        description="Process paths that do not clearly reach an end event or outcomes that are not represented by an end event.")

    consistency_issues: list[str] = Field(
        description="Contradictions or sequencing ambiguities in tasks, inputs, outputs, or handoffs.")
    
    participant_modeling_issues: list[str] = Field(
        description="Problems with pools, lanes, internal roles, or external participants.")

    external_participant_scope_issues: list[str] = Field(
        description="External participants that are mentioned but not clearly modeled as separate pools or explicitly declared outside the modeling scope.")

#llm usati per il workflow
draft_llm = ChatOpenAI(model="gpt-4.1-mini",temperature=0.25,max_tokens=2500,).with_retry(stop_after_attempt=3)

review_llm = ChatOpenAI(model="gpt-4.1-mini",temperature=0,max_tokens=2000)

revise_llm = ChatOpenAI(model="gpt-4.1-mini",temperature=0.25,max_tokens=2500,).with_retry(stop_after_attempt=3)


structured_reviewer = review_llm.with_structured_output(BPMNReadinessReview).with_retry(stop_after_attempt=3)


# NODO 1: Draft BPMN Brief

def draft_bpmn_brief(state: BPMNState) -> dict:
    prompt = f"""
    You are a BPMN consultant.

    Transform the following rough process discovery notes into a structured BPMN-ready brief.

    Raw notes:
    {state["raw_notes"]}

    The brief must include:
    - Process name
    - Process objective
    - Scope
    - Pools / participants
    - Lanes / roles
    - Start event
    - End event
    - Tasks
    - Gateways / decision logic
    - Exceptions or alternative paths
    - Inputs and outputs
    - Open questions
    - BPMN modeling notes

    BPMN pool and lane rule:
    Use one pool for a single organization or process participant, and use lanes for internal roles
    such as Employee, Manager, Department, or Responsible Officer.
    Use separate pools only when the actors are independent participants, such as Customer and Bank,
    Company and Supplier, or Candidate and Company.
    Activities inside the same pool should be connected with Sequence Flow.
    Interactions between different pools should be represented as Message Flow.

    Do not invent missing facts. If information is missing, list it under Open questions.
    """

    response = draft_llm.invoke(prompt).content

    return {
        "bpmn_brief": response,
        "brief_history": [response],
    }



#NODO 2: Review BPMN Brief

def review_bpmn_readiness(state: BPMNState) -> dict:
    prompt = f"""
    You are a senior BPMN consultant reviewing a process brief before it is modeled.

    BPMN brief:
    {state["bpmn_brief"]}

    Review whether this brief contains enough information to create a BPMN diagram.

    Check specifically:
    - process scope
    - whether pools represent independent participants
    - whether internal roles are modeled as lanes inside the same pool
    - start event
    - end event
    - main task sequence
    - gateways or decision points
    - gateway conditions
    - exceptions or alternative paths
    - inputs and outputs
    - open questions vs confirmed process facts

    Pool and lane review rule:
    If the actors belong to the same organization or process participant, they should usually be lanes
    in one pool. Separate pools should be used only for independent participants. Flag unclear or
    incorrect pool/lane choices as missing information or feedback.

    Decision rule:
    Use "approved" only if the brief is clear enough to be modeled in BPMN.
    Use "revise" if important BPMN information is missing, ambiguous, or mixed with assumptions.

    Missing information should be written as specific clarification questions a consultant could ask the client.
    """

    review = structured_reviewer.invoke(prompt)

    return {
    "review_status": review.review_status,
    "readiness_score": review.readiness_score,
    "feedback": review.feedback,
    "base_model_status": review.base_model_status,
    "base_model_score": review.base_model_score,
    "extended_model_status": review.extended_model_status,
    "extended_model_score": review.extended_model_score,
    "recommended_scope": review.recommended_scope,
    "missing_information": review.missing_information,
    "missing_information_items": [
        item.model_dump() for item in review.missing_information_items
    ],
    "unconfirmed_modeled_paths": review.unconfirmed_modeled_paths,
    "bpmn_semantic_violations": review.bpmn_semantic_violations,
    "gateway_coverage_issues": review.gateway_coverage_issues,
    "branch_completion_issues": review.branch_completion_issues,
    "end_event_issues": review.end_event_issues,
    "consistency_issues": review.consistency_issues,
    "participant_modeling_issues": review.participant_modeling_issues,
    "external_participant_scope_issues": review.external_participant_scope_issues,
    "review_history": [review.feedback],
}


#NODO 3: Revise BPMN Brief
def revise_bpmn_brief(state: BPMNState) -> dict:
    prompt = f"""
    You are a BPMN consultant improving a process brief after review.

    Original raw notes:
    {state["raw_notes"]}

    Current BPMN brief:
    {state["bpmn_brief"]}

    Reviewer feedback:
    {state["feedback"]}

    Missing information / clarification questions:
    {state["missing_information"]}

    Classified missing information:
    {state["missing_information_items"]}

    Unconfirmed modeled paths:
    {state["unconfirmed_modeled_paths"]}

    Recommended scope:
    {state["recommended_scope"]}

    BPMN semantic violations:
    {state["bpmn_semantic_violations"]}

    Gateway coverage issues:
    {state["gateway_coverage_issues"]}

    Branch completion issues:
    {state["branch_completion_issues"]}

    End event issues:
    {state["end_event_issues"]}

    Consistency issues:
    {state["consistency_issues"]}

    Participant modeling issues:
    {state["participant_modeling_issues"]}

    External participant scope issues:
    {state["external_participant_scope_issues"]}

    Revise the BPMN brief to make it more ready for BPMN modeling.

    Keep the same structure:
    - Process name
    - Process objective
    - Scope
    - Pools / participants
    - Lanes / roles
    - Start event
    - End event
    - Tasks
    - Gateways / decision logic
    - Exceptions or alternative paths
    - Inputs and outputs
    - Open questions
    - BPMN modeling notes

    BPMN pool and lane rule:
    Use one pool for a single organization or process participant, and use lanes for internal roles.
    Use separate pools only for independent participants. Use Sequence Flow inside one pool and
    Message Flow between separate pools.

    Do not invent missing facts.
    If something is still missing, keep it under Open questions.
    """

    response = revise_llm.invoke(prompt).content

    return {
        "bpmn_brief": response,
        "iteration": state["iteration"] + 1,
        "brief_history": [response],
    }


#ROUTING FUNCTION

def route_review(state: BPMNState) -> Literal["approved", "revise"]:
    if state["review_status"] == "approved":
        return "approved"

    if state["iteration"] >= state["max_iterations"]:
        return "approved"

    return "revise"



#costruzione grafo
graph = StateGraph(BPMNState)

graph.add_node("draft_bpmn_brief", draft_bpmn_brief)
graph.add_node("review_bpmn_readiness", review_bpmn_readiness)
graph.add_node("revise_bpmn_brief", revise_bpmn_brief)


graph.add_edge(START, "draft_bpmn_brief")
graph.add_edge("draft_bpmn_brief", "review_bpmn_readiness")

graph.add_conditional_edges("review_bpmn_readiness", route_review, {'approved': END, 'revise': "revise_bpmn_brief"})

graph.add_edge("revise_bpmn_brief", "review_bpmn_readiness")

checkpointer = InMemorySaver()
workflow =graph.compile(checkpointer=checkpointer)


def create_bpmn_readiness_workflow():
    return workflow


#RUN FUNCTION

def run_workflow(raw_notes: str, thread_id: str, max_iterations: int = 5,) -> BPMNState:
    initial_state = {
        "raw_notes": raw_notes,
        "iteration": 1,
        "max_iterations": max_iterations,
        "brief_history": [],
        "review_history": [],
    }

    config = {"configurable": {"thread_id": thread_id}}

    return workflow.invoke(initial_state, config=config)


def stream_workflow(raw_notes: str, thread_id: str, max_iterations: int = 5):
    initial_state = {
        "raw_notes": raw_notes,
        "iteration": 1,
        "max_iterations": max_iterations,
        "brief_history": [],
        "review_history": [],
    }

    config = {"configurable": {"thread_id": thread_id}}

    yield from workflow.stream(initial_state, config=config, stream_mode="updates")

# stato corrente del workflow
def get_current_state(thread_id: str):
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    return workflow.get_state(config)


def get_history(thread_id: str):
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    return list(workflow.get_state_history(config))
