"""Streamlit application entry point for the banking support multi-agent demo."""

from __future__ import annotations

import uuid

import pandas as pd
import plotly.express as px
import streamlit as st

from banking_support.database import (
    get_all_interaction_logs,
    get_all_tickets,
    get_session,
    init_db,
    seed_demo_data,
    update_ticket_status,
)
from banking_support.evaluation.evaluator import evaluate_classifier
from banking_support.orchestrator import process_customer_message

TEST_SCENARIOS: dict[str, str] = {
    "Positive Feedback": "Thanks for sorting out my net banking login issue.",
    "Negative Feedback": "My debit card replacement still hasn't arrived.",
    "Query": "Could you check the status of ticket 650932?",
    "General/Other": "What is your current mortgage interest rate?",
}


def _init_session_state() -> None:
    """Initialize Streamlit session state keys used by the dashboard."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "recent_messages" not in st.session_state:
        st.session_state.recent_messages = []
    if "last_ticket_number" not in st.session_state:
        st.session_state.last_ticket_number = None
    if "customer_message" not in st.session_state:
        st.session_state.customer_message = ""
    if "evaluation_results" not in st.session_state:
        st.session_state.evaluation_results = None


def _tickets_dataframe() -> pd.DataFrame:
    """Load support tickets into a Pandas DataFrame for display.

    Returns:
        pd.DataFrame: Ticket table rows.
    """
    with get_session() as session:
        tickets = get_all_tickets(session)

    if not tickets:
        return pd.DataFrame(
            columns=[
                "ticket_number",
                "customer_name",
                "message",
                "status",
                "created_at",
                "updated_at",
            ]
        )

    return pd.DataFrame(
        [
            {
                "ticket_number": ticket.ticket_number,
                "customer_name": ticket.customer_name,
                "message": ticket.message,
                "status": ticket.status,
                "created_at": ticket.created_at,
                "updated_at": ticket.updated_at,
            }
            for ticket in tickets
        ]
    )


def _interaction_logs_dataframe() -> pd.DataFrame:
    """Load interaction logs into a Pandas DataFrame for display.

    Returns:
        pd.DataFrame: Interaction log rows.
    """
    with get_session() as session:
        logs = get_all_interaction_logs(session)

    if not logs:
        return pd.DataFrame(
            columns=[
                "session_id",
                "customer_message",
                "classification",
                "agent_path",
                "ticket_number",
                "success",
                "response",
                "created_at",
            ]
        )

    return pd.DataFrame(
        [
            {
                "session_id": log.session_id,
                "customer_message": log.customer_message,
                "classification": log.classification,
                "agent_path": log.agent_path,
                "ticket_number": log.ticket_number,
                "success": log.success,
                "response": log.response,
                "created_at": log.created_at,
            }
            for log in logs
        ]
    )


def _render_simulator_tab() -> None:
    """Render the customer support simulator section."""
    st.subheader("Customer Support Simulator")
    customer_name = st.text_input("Customer Name", value="Guest")
    customer_message = st.text_area(
        "Customer Message",
        key="customer_message",
        height=140,
        placeholder="Enter a customer message to route through the multi-agent workflow.",
    )

    if st.button("Submit Message", type="primary"):
        if not customer_message.strip():
            st.warning("Please enter a message before submitting.")
            return

        with st.spinner("Routing message through agents..."):
            result = process_customer_message(
                customer_message=customer_message,
                customer_name=customer_name or "Guest",
                session_id=st.session_state.session_id,
                recent_messages=st.session_state.recent_messages,
                last_ticket_number=st.session_state.last_ticket_number,
            )

        st.session_state.recent_messages.append(customer_message)
        if result.ticket_number:
            st.session_state.last_ticket_number = result.ticket_number

        st.success("Workflow completed.")
        st.markdown("**Classification**")
        st.write(result.classification)
        st.markdown("**Agent Path**")
        st.write(result.agent_path)
        if result.ticket_number:
            st.markdown("**Ticket Number**")
            st.write(result.ticket_number)
        st.markdown("**Response**")
        st.info(result.response)
        if result.reasoning:
            st.markdown("**Classifier Reasoning**")
            st.caption(result.reasoning)

    if st.session_state.recent_messages:
        st.markdown("**Recent Session Messages**")
        for index, message in enumerate(st.session_state.recent_messages, start=1):
            st.write(f"{index}. {message}")
        if st.session_state.last_ticket_number:
            st.caption(
                f"Last ticket in session: {st.session_state.last_ticket_number}"
            )


def _render_tickets_tab() -> None:
    """Render the support tickets table and optional status updater."""
    st.subheader("Support Tickets")
    tickets_df = _tickets_dataframe()
    status_filter = st.selectbox(
        "Filter by Status",
        options=["All", "Unresolved", "Resolved", "In Progress"],
        index=0,
    )

    if status_filter != "All" and not tickets_df.empty:
        tickets_df = tickets_df[tickets_df["status"] == status_filter]

    st.dataframe(tickets_df, use_container_width=True)

    if not tickets_df.empty:
        st.markdown("**Update Ticket Status (Demo)**")
        ticket_numbers = tickets_df["ticket_number"].tolist()
        selected_ticket = st.selectbox("Ticket Number", options=ticket_numbers)
        new_status = st.selectbox(
            "New Status",
            options=["Unresolved", "In Progress", "Resolved"],
        )
        if st.button("Update Status"):
            with get_session() as session:
                updated = update_ticket_status(session, selected_ticket, new_status)
            if updated is None:
                st.error("Ticket could not be updated.")
            else:
                st.success(f"Ticket #{selected_ticket} updated to {new_status}.")
                st.rerun()


def _render_logs_tab() -> None:
    """Render interaction logs and an optional classification chart."""
    st.subheader("Interaction Logs")
    logs_df = _interaction_logs_dataframe()
    st.dataframe(logs_df, use_container_width=True)

    if not logs_df.empty:
        chart_df = (
            logs_df.groupby("classification")
            .size()
            .reset_index(name="count")
            .rename(columns={"classification": "Classification"})
        )
        figure = px.bar(
            chart_df,
            x="Classification",
            y="count",
            title="Interactions by Classification",
        )
        st.plotly_chart(figure, use_container_width=True)


def _render_test_scenarios_tab() -> None:
    """Render preset test scenario buttons for the capstone demo."""
    st.subheader("Test Scenarios")
    st.write("Load a preset message into the simulator tab.")

    columns = st.columns(2)
    for index, (label, message) in enumerate(TEST_SCENARIOS.items()):
        column = columns[index % 2]
        with column:
            st.markdown(f"**{label}**")
            st.caption(message)
            if st.button(f"Use {label} Example", key=f"scenario_{label}"):
                st.session_state.customer_message = message
                st.info(f"Loaded {label} example. Open the Simulator tab to submit it.")


def _render_evaluation_tab() -> None:
    """Render classifier evaluation metrics and confusion matrix output."""
    st.subheader("Classifier Evaluation")
    st.warning(
        "Running evaluation will call the OpenAI API for messages that are not "
        "handled by rule-based routing."
    )

    if st.button("Run Classifier Evaluation"):
        with st.spinner("Evaluating classifier against labeled test cases..."):
            st.session_state.evaluation_results = evaluate_classifier()

    results = st.session_state.evaluation_results
    if results is None:
        return

    metric_columns = st.columns(4)
    metric_columns[0].metric("Total Cases", results["total_test_cases"])
    metric_columns[1].metric("Correct", results["correct_classifications"])
    metric_columns[2].metric("Incorrect", results["incorrect_classifications"])
    metric_columns[3].metric("Accuracy", f"{results['accuracy_percentage']}%")

    st.markdown("**Confusion Matrix**")
    confusion_df = pd.DataFrame(
        [{"pair": pair, "count": count} for pair, count in results["confusion_matrix"].items()]
    )
    st.dataframe(confusion_df, use_container_width=True)

    if results["misclassified"]:
        st.markdown("**Misclassified Examples**")
        st.dataframe(pd.DataFrame(results["misclassified"]), use_container_width=True)


def main() -> None:
    """Render the banking support dashboard and initialize persistence."""
    init_db()
    seed_demo_data()
    _init_session_state()

    st.set_page_config(
        page_title="Banking Customer Support AI Agent",
        page_icon=":bank:",
        layout="wide",
    )
    st.title("Banking Customer Support AI Agent")
    st.caption("Multi-agent workflow for feedback handling and ticket status queries.")

    tabs = st.tabs(
        [
            "Simulator",
            "Support Tickets",
            "Interaction Logs",
            "Test Scenarios",
            "Evaluation",
        ]
    )

    with tabs[0]:
        _render_simulator_tab()
    with tabs[1]:
        _render_tickets_tab()
    with tabs[2]:
        _render_logs_tab()
    with tabs[3]:
        _render_test_scenarios_tab()
    with tabs[4]:
        _render_evaluation_tab()


if __name__ == "__main__":
    main()
