"""Assemble the LangGraph: nodes + conditional edges."""
from langgraph.graph import StateGraph, END
from app.state import AgentState
from app.nodes.scrape import scrape_leads
from app.nodes.pick import pick_next_lead, route_after_pick
from app.nodes.find_email import find_email_node, route_after_find
from app.nodes.tailor import tailor_resume_node
from app.nodes.write import write_email_node
from app.nodes.send import send_email_node
from app.nodes.rescrape import rescrape_leads


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("scrape", scrape_leads)
    g.add_node("pick", pick_next_lead)
    g.add_node("find_email", find_email_node)
    g.add_node("tailor", tailor_resume_node)
    g.add_node("write", write_email_node)
    g.add_node("send", send_email_node)
    g.add_node("rescrape", rescrape_leads)

    g.set_entry_point("scrape")
    g.add_edge("scrape", "pick")
    g.add_conditional_edges("pick", route_after_pick,
                            {"done": END, "continue": "find_email", "rescrape": "rescrape"})
    g.add_edge("rescrape", "pick")
    g.add_conditional_edges("find_email", route_after_find,
                            {"skip": "pick", "proceed": "tailor"})
    g.add_edge("tailor", "write")
    g.add_edge("write", "send")
    g.add_edge("send", "pick")
    return g.compile()
