import streamlit as st

from bpmn_readiness_workflow import get_current_state, stream_workflow


NODE_LABELS = {
    "draft_bpmn_brief": "Drafting BPMN brief",
    "review_bpmn_readiness": "Reviewing BPMN readiness",
    "revise_bpmn_brief": "Revising missing modeling information",
}

ISSUE_SECTIONS = {
    "Missing Information": "missing_information",
    "Unconfirmed Modeled Paths": "unconfirmed_modeled_paths",
    "BPMN Semantic Violations": "bpmn_semantic_violations",
    "Gateway Coverage Issues": "gateway_coverage_issues",
    "Branch Completion Issues": "branch_completion_issues",
    "End Event Issues": "end_event_issues",
    "Consistency Issues": "consistency_issues",
    "Participant Modeling Issues": "participant_modeling_issues",
    "External Participant Scope Issues": "external_participant_scope_issues",
}


st.title("BPMN Consultant Assistant")

thread_id = st.sidebar.text_input("Session ID", value="default-process-session")
max_iterations = st.sidebar.slider("Max review iterations", 1, 5, 3)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_result" not in st.session_state:
    st.session_state.last_result = None

user_message = st.chat_input("Add process discovery notes...")

if user_message:
    st.session_state.messages.append(user_message)

for message in st.session_state.messages:
    st.chat_message("user").write(message)

raw_notes = "\n".join(st.session_state.messages).strip()

if user_message and raw_notes:
    with st.status("Running BPMN readiness workflow...", expanded=True) as status:
        for update in stream_workflow(
            raw_notes=raw_notes,
            thread_id=thread_id,
            max_iterations=max_iterations,
        ):
            for node_name, node_output in update.items():
                label = NODE_LABELS.get(node_name, f"Running {node_name}")
                st.write(label)

                if node_name == "review_bpmn_readiness":
                    score = node_output.get("readiness_score")
                    review_status = node_output.get("review_status")
                    recommended_scope = node_output.get("recommended_scope")
                    issue_count = sum(
                        len(node_output.get(field_name, []))
                        for field_name in ISSUE_SECTIONS.values()
                    )
                    st.write(
                        f"Readiness review: {review_status} ({score}/10), "
                        f"{issue_count} issues found"
                    )
                    if recommended_scope:
                        st.write(f"Recommended scope: {recommended_scope}")

        status.update(label="BPMN workflow completed", state="complete")

    current_state = get_current_state(thread_id)
    st.session_state.last_result = current_state.values

result = st.session_state.last_result

if result:
    st.subheader("BPMN Brief")
    st.markdown(result["bpmn_brief"])

    st.subheader("Readiness Review")
    st.write(result["review_status"])
    st.write(result["readiness_score"])
    st.write(result["feedback"])

    st.subheader("Model Scope Assessment")
    st.write(f"Recommended scope: {result.get('recommended_scope')}")
    st.write(
        f"Base model: {result.get('base_model_status')} "
        f"({result.get('base_model_score')}/10)"
    )
    st.write(
        f"Extended model: {result.get('extended_model_status')} "
        f"({result.get('extended_model_score')}/10)"
    )

    missing_items = result.get("missing_information_items", [])
    if missing_items:
        st.subheader("Classified Missing Information")
        for item in missing_items:
            st.write(
                f"- [{item.get('severity')}] {item.get('question')} "
                f"(affects base model: {item.get('affects_base_model')})"
            )
            st.caption(
                f"{item.get('related_bpmn_element')}: {item.get('reason')}"
            )

    for title, field_name in ISSUE_SECTIONS.items():
        issues = result.get(field_name, [])
        if issues:
            st.subheader(title)
            for issue in issues:
                st.write(f"- {issue}")
