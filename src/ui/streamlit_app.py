"""
Streamlit Web Interface
Web UI for the multi-agent research system.

Run with: streamlit run src/ui/streamlit_app.py
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import streamlit as st
import asyncio
import yaml
from datetime import datetime
from typing import Dict, Any
from dotenv import load_dotenv

from src.autogen_orchestrator import AutoGenOrchestrator

# Load environment variables
load_dotenv()


def load_config():
    """Load configuration file."""
    config_path = Path("config.yaml")
    if config_path.exists():
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    return {}


def initialize_session_state():
    """Initialize Streamlit session state."""
    if 'history' not in st.session_state:
        st.session_state.history = []

    if 'orchestrator' not in st.session_state:
        config = load_config()
        # Initialize AutoGen orchestrator
        try:
            st.session_state.orchestrator = AutoGenOrchestrator(config)
        except Exception as e:
            st.error(f"Failed to initialize orchestrator: {e}")
            st.session_state.orchestrator = None

    if 'show_traces' not in st.session_state:
        st.session_state.show_traces = False

    if 'show_safety_log' not in st.session_state:
        st.session_state.show_safety_log = False

    if 'safety_manager' not in st.session_state:
        config = load_config()
        try:
            from src.guardrails.safety_manager import SafetyManager
            safety_config = config.get("safety", {})
            st.session_state.safety_manager = SafetyManager(safety_config)
        except Exception as e:
            st.session_state.safety_manager = None


async def process_query(query: str) -> Dict[str, Any]:
    """
    Process a query through the orchestrator.

    Args:
        query: Research query to process

    Returns:
        Result dictionary with response, citations, and metadata
    """
    orchestrator = st.session_state.orchestrator

    if orchestrator is None:
        return {
            "query": query,
            "error": "Orchestrator not initialized",
            "response": "Error: System not properly initialized. Please check your configuration.",
            "citations": [],
            "metadata": {}
        }

    try:
        # Process query through AutoGen orchestrator
        result = orchestrator.process_query(query)

        # Check for errors
        if "error" in result:
            return result

        # Extract citations from conversation history
        citations = extract_citations(result)

        # Extract agent traces for display
        agent_traces = extract_agent_traces(result)

        # Format metadata
        metadata = result.get("metadata", {})
        metadata["agent_traces"] = agent_traces
        metadata["citations"] = citations
        metadata["critique_score"] = calculate_quality_score(result)

        return {
            "query": query,
            "response": result.get("response", ""),
            "citations": citations,
            "metadata": metadata
        }

    except Exception as e:
        return {
            "query": query,
            "error": str(e),
            "response": f"An error occurred: {str(e)}",
            "citations": [],
            "metadata": {"error": True}
        }


def extract_citations(result: Dict[str, Any]) -> list:
    """Extract citations from research result."""
    citations = []

    # Look through conversation history for citations
    for msg in result.get("conversation_history", []):
        content = msg.get("content", "")

        # Find URLs in content
        import re
        urls = re.findall(r'https?://[^\s<>"{}|\\^`\[\]]+', content)

        # Find citation patterns like [Source: Title]
        citation_patterns = re.findall(r'\[Source: ([^\]]+)\]', content)

        for url in urls:
            if url not in citations:
                citations.append(url)

        for citation in citation_patterns:
            if citation not in citations:
                citations.append(citation)

    return citations[:10]  # Limit to top 10


def extract_agent_traces(result: Dict[str, Any]) -> Dict[str, list]:
    """Extract agent execution traces from conversation history."""
    traces = {}

    for i, msg in enumerate(result.get("conversation_history", []), 1):
        agent = msg.get("source", "Unknown")
        content = msg.get("content", "")
        timestamp = msg.get("timestamp", "")

        if agent not in traces:
            traces[agent] = []

        traces[agent].append({
            "action_type": "message",
            "details": content,
            "step": i,
            "timestamp": timestamp,
            "preview": content[:150] + "..." if len(content) > 150 else content
        })

    return traces


def calculate_quality_score(result: Dict[str, Any]) -> float:
    """Calculate a quality score based on various factors."""
    score = 5.0  # Base score

    metadata = result.get("metadata", {})

    # Add points for sources
    num_sources = metadata.get("num_sources", 0)
    score += min(num_sources * 0.5, 2.0)

    # Add points for critique
    if metadata.get("critique"):
        score += 1.0

    # Add points for conversation length (indicates thorough discussion)
    num_messages = metadata.get("num_messages", 0)
    score += min(num_messages * 0.1, 2.0)

    return min(score, 10.0)  # Cap at 10


def display_response(result: Dict[str, Any]):
    """
    Display query response.

    TODO: YOUR CODE HERE
    - Format response nicely
    - Show citations with links
    - Display sources
    - Show safety events if any
    """
    # Check for errors
    if "error" in result:
        st.error(f"Error: {result['error']}")
        return

    # Display response
    st.markdown("### Response")
    response = result.get("response", "")
    st.markdown(response)

    # Display citations
    citations = result.get("citations", [])
    if citations:
        with st.expander("📚 Citations", expanded=False):
            for i, citation in enumerate(citations, 1):
                # Check if citation is a URL
                if citation.startswith("http://") or citation.startswith("https://"):
                    st.markdown(f"**[{i}]** [{citation}]({citation})")
                else:
                    st.markdown(f"**[{i}]** {citation}")

    # Display metadata
    metadata = result.get("metadata", {})

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Sources Used", metadata.get("num_sources", 0))
    with col2:
        score = metadata.get("critique_score", 0)
        st.metric("Quality Score", f"{score:.2f}")

    # Safety events
    safety_events = metadata.get("safety_events", [])
    if safety_events:
        with st.expander("⚠️ Safety Events", expanded=True):
            for event in safety_events:
                event_type = event.get("type", "unknown")
                violations = event.get("violations", [])
                st.warning(f"{event_type.upper()}: {len(violations)} violation(s) detected")
                for violation in violations:
                    st.text(f"  • {violation.get('reason', 'Unknown')}")

    # Agent traces
    if st.session_state.show_traces:
        agent_traces = metadata.get("agent_traces", {})
        if agent_traces:
            display_agent_traces(agent_traces)


def display_agent_traces(traces: Dict[str, Any]):
    """
    Display agent execution traces.

    TODO: YOUR CODE HERE
    - Format traces nicely
    - Show agent workflow
    - Display timing information
    """
    with st.expander("🔍 Agent Traces", expanded=False):
        # Define agent order for workflow visualization
        agent_order = ["Planner", "Researcher", "Writer", "Critic"]

        # Sort agents by workflow order
        sorted_agents = []
        for agent in agent_order:
            if agent in traces:
                sorted_agents.append(agent)
        for agent in traces.keys():
            if agent not in sorted_agents:
                sorted_agents.append(agent)

        for agent_name in sorted_agents:
            actions = traces[agent_name]
            st.markdown(f"### {agent_name}")

            for action in actions:
                step = action.get("step", 0)
                action_type = action.get("action_type", "unknown")
                preview = action.get("preview", "")
                timestamp = action.get("timestamp", "")

                with st.container():
                    col1, col2 = st.columns([1, 4])
                    with col1:
                        st.markdown(f"**Step {step}**")
                        if timestamp:
                            st.caption(timestamp)
                    with col2:
                        st.markdown(f"**{action_type}**")
                        st.text(preview)
                st.divider()


def display_sidebar():
    """Display sidebar with settings and statistics."""
    with st.sidebar:
        st.title("⚙️ Settings")

        # Show traces toggle
        st.session_state.show_traces = st.checkbox(
            "Show Agent Traces",
            value=st.session_state.show_traces
        )

        # Show safety log toggle
        st.session_state.show_safety_log = st.checkbox(
            "Show Safety Log",
            value=st.session_state.show_safety_log
        )

        st.divider()

        st.title("📊 Statistics")

        # TODO: Get actual statistics
        st.metric("Total Queries", len(st.session_state.history))

        # Get safety statistics
        safety_events_count = 0
        if st.session_state.safety_manager:
            safety_stats = st.session_state.safety_manager.get_safety_stats()
            safety_events_count = safety_stats.get("total_events", 0)
        else:
            # Calculate from history metadata
            for item in st.session_state.history:
                result = item.get("result", {})
                metadata = result.get("metadata", {})
                safety_events = metadata.get("safety_events", [])
                safety_events_count += len(safety_events)

        st.metric("Safety Events", safety_events_count)

        st.divider()

        # Clear history button
        if st.button("Clear History"):
            st.session_state.history = []
            st.rerun()

        # About section
        st.divider()
        st.markdown("### About")
        config = load_config()
        system_name = config.get("system", {}).get("name", "Research Assistant")
        topic = config.get("system", {}).get("topic", "General")
        st.markdown(f"**System:** {system_name}")
        st.markdown(f"**Topic:** {topic}")


def display_history():
    """Display query history."""
    if not st.session_state.history:
        return

    with st.expander("📜 Query History", expanded=False):
        for i, item in enumerate(reversed(st.session_state.history), 1):
            timestamp = item.get("timestamp", "")
            query = item.get("query", "")
            st.markdown(f"**{i}.** [{timestamp}] {query}")


def main():
    """Main Streamlit app."""
    st.set_page_config(
        page_title="Multi-Agent Research Assistant",
        page_icon="🤖",
        layout="wide"
    )

    initialize_session_state()

    # Header
    st.title("🤖 Multi-Agent Research Assistant")
    st.markdown("Ask me anything about your research topic!")

    # Sidebar
    display_sidebar()

    # Main area
    col1, col2 = st.columns([2, 1])

    with col1:
        # Query input
        query = st.text_area(
            "Enter your research query:",
            height=100,
            placeholder="e.g., What are the latest developments in explainable AI for novice users?"
        )

        # Submit button
        if st.button("🔍 Search", type="primary", use_container_width=True):
            if query.strip():
                with st.spinner("Processing your query..."):
                    # Process query
                    result = asyncio.run(process_query(query))

                    # Add to history
                    st.session_state.history.append({
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "query": query,
                        "result": result
                    })

                    # Display result
                    st.divider()
                    display_response(result)
            else:
                st.warning("Please enter a query.")

        # History
        display_history()

    with col2:
        st.markdown("### 💡 Example Queries")
        examples = [
            "What are the key principles of user-centered design?",
            "Explain recent advances in AR usability research",
            "Compare different approaches to AI transparency",
            "What are ethical considerations in AI for education?",
        ]

        for example in examples:
            if st.button(example, use_container_width=True):
                st.session_state.example_query = example
                st.rerun()

        # If example was clicked, populate the text area
        if 'example_query' in st.session_state:
            st.info(f"Example query selected: {st.session_state.example_query}")
            del st.session_state.example_query

        st.divider()

        st.markdown("### ℹ️ How It Works")
        st.markdown("""
        1. **Planner** breaks down your query
        2. **Researcher** gathers evidence
        3. **Writer** synthesizes findings
        4. **Critic** verifies quality
        5. **Safety** checks ensure appropriate content
        """)

    # Safety log (if enabled)
    if st.session_state.show_safety_log:
        st.divider()
        st.markdown("### 🛡️ Safety Event Log")
        # TODO: Display safety events from safety manager

        # Get safety events from safety manager or history
        safety_events = []
        if st.session_state.safety_manager:
            safety_events = st.session_state.safety_manager.get_safety_events()
        else:
            # Collect from history
            for item in st.session_state.history:
                result = item.get("result", {})
                metadata = result.get("metadata", {})
                events = metadata.get("safety_events", [])
                safety_events.extend(events)

        if safety_events:
            for event in reversed(safety_events[-20:]):  # Show last 20 events
                event_type = event.get("type", "unknown")
                is_safe = event.get("safe", True)
                violations = event.get("violations", [])
                timestamp = event.get("timestamp", "")
                content_preview = event.get("content_preview", "")

                with st.container():
                    if not is_safe:
                        st.warning(f"**{event_type.upper()}** - {len(violations)} violation(s)")
                        for violation in violations:
                            reason = violation.get("reason", "Unknown")
                            st.text(f"  • {reason}")
                    else:
                        st.success(f"**{event_type.upper()}** - Safe")

                    if timestamp:
                        st.caption(f"Time: {timestamp}")
                    if content_preview:
                        st.text(f"Content: {content_preview}")
                    st.divider()
        else:
            st.info("No safety events recorded.")


if __name__ == "__main__":
    main()
