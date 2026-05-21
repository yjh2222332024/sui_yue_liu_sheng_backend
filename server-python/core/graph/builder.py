"""LangGraph graph builder - Assemble nodes and edges.

Usage:
    from core.graph.builder import build_graph
    graph = build_graph()  # No checkpointer (testing)
    graph = build_graph(checkpointer=redis_saver)  # Production
"""
from __future__ import annotations

from langgraph.graph import StateGraph, START, END

from core.graph.state import PipelineState
from core.graph.nodes import (
    companion_extract,
    director_storyboard,
    tts_generate,
    image_generate,
    video_generate,
    transition_align,
    synthesize,
    upload_complete,
    hitl_assets,
    hitl_storyboard,
    hitl_final,
)


def build_graph(checkpointer=None):
    """Build and compile the Agentic pipeline graph.

    Graph structure (Phase 2 simplified, companion_extract always returns empty):

        START -> companion_extract -> director_storyboard
                                              |
                                     hitl_storyboard -> tts_generate
                                              |
                                     image_generate -> video_generate
                                              |
                                     transition_align -> synthesize
                                              |
                                     hitl_final -> upload_complete -> END

    Phase 5: After Companion implementation, a conditional edge between
    companion_extract and director_storyboard routes via hitl_assets
    based on missing_assets.

    Args:
        checkpointer: Checkpoint storage. None = no persistence (testing).
                      Pass RedisSaver instance for production.

    Returns:
        CompiledGraph, ready to invoke().
    """
    graph = StateGraph(PipelineState)

    # -- Add nodes --
    graph.add_node("companion_extract", companion_extract)
    graph.add_node("director_storyboard", director_storyboard)
    graph.add_node("hitl_assets", hitl_assets)
    graph.add_node("hitl_storyboard", hitl_storyboard)
    graph.add_node("tts_generate", tts_generate)
    graph.add_node("image_generate", image_generate)
    graph.add_node("video_generate", video_generate)
    graph.add_node("transition_align", transition_align)
    graph.add_node("synthesize", synthesize)
    graph.add_node("hitl_final", hitl_final)
    graph.add_node("upload_complete", upload_complete)

    # -- Linear edges --
    graph.add_edge(START, "companion_extract")
    graph.add_edge("companion_extract", "director_storyboard")
    graph.add_edge("hitl_assets", "director_storyboard")
    graph.add_edge("director_storyboard", "hitl_storyboard")
    graph.add_edge("hitl_storyboard", "tts_generate")
    graph.add_edge("tts_generate", "image_generate")
    graph.add_edge("image_generate", "video_generate")
    graph.add_edge("video_generate", "transition_align")
    graph.add_edge("transition_align", "synthesize")
    graph.add_edge("synthesize", "hitl_final")
    graph.add_edge("hitl_final", "upload_complete")
    graph.add_edge("upload_complete", END)

    # -- Phase 5 TODO: Replace with conditional edge --
    # After companion_extract is implemented, replace with:
    # graph.add_conditional_edges(
    #     "companion_extract",
    #     route_asset_check,
    #     {"missing": "hitl_assets", "complete": "director_storyboard"}
    # )

    return graph.compile(checkpointer=checkpointer)
