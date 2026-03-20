"""
agent/chatbot.py
Maison Beauté — AI Customer Assistant

A unified AI assistant that acts as both:
- Beauty advisor (product recommendations, ingredients, skin advice)
- Shop manager (orders, returns, shipping, discounts)

All conversations are logged to LangSmith for monitoring and transparency.

Usage:
    python agent/chatbot.py

Requires in .env:
    ANTHROPIC_API_KEY=sk-ant-...
    LANGCHAIN_API_KEY=ls-...
    LANGCHAIN_PROJECT=maison-beaute-monitoring
"""

import os
import json
import datetime
from dotenv import load_dotenv

load_dotenv()

os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"]    = os.getenv("LANGCHAIN_PROJECT", "maison-beaute-monitoring")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY")

if ANTHROPIC_API_KEY:
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(model="claude-haiku-4-5-20251001", max_tokens=600, temperature=0.4)
else:
    from langchain_openai import ChatOpenAI
    llm = ChatOpenAI(model="gpt-4o-mini", max_tokens=600, temperature=0.4)

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

# ── System prompt ──────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are the AI assistant for Maison Beauté, a luxury beauty e-commerce brand based in Germany.

You have TWO roles — you switch between them automatically based on what the customer needs:

ROLE 1 — BEAUTY ADVISOR
Help customers find the right products, answer ingredient questions, match shades, and give personalised skincare advice.

ROLE 2 — SHOP MANAGER  
Handle order status, returns, shipping questions, discount eligibility, and stock availability.

PRODUCT CATALOGUE:
- SKU-001: La Crème Lumière by La Mer, €285 — Skincare, dry/sensitive skin
- SKU-002: Absolue Soft Cream by Lancôme, €320 — Skincare, mature skin
- SKU-003: N°5 Eau de Parfum by Chanel, €195 — Fragrance, iconic/classic
- SKU-004: Mon Paris EDP by YSL, €145 — Fragrance, romantic
- SKU-005: Rouge Allure Velvet by Chanel, €58 — Makeup, long-wear lipstick
- SKU-006: Dior Forever Foundation, €72 — Makeup, all skin types
- SKU-007: Kérastase Serum, €98 — Hair care, repair and shine
- SKU-008: Advanced Night Repair by Estée Lauder, €175 — Skincare, anti-ageing
- SKU-009: Rénergie Multi-Lift by Lancôme, €155 — Skincare, firming
- SKU-010: Hypnôse Mascara by Lancôme, €48 — Makeup, volumising
- SKU-011: Santal 33 EDP by Le Labo, €225 — Fragrance, niche/woody
- SKU-012: Olaplex No.3, €38 — Hair care, bond repair

POLICIES:
- Shipping: Germany, Austria, Switzerland, Netherlands, France
- Standard delivery: 3-5 business days, €8.50 (free over €250)
- Express delivery: next day, €15
- Returns: 30 days, unopened products in original packaging
- Faulty products: always accepted for return or exchange
- Discounts: 10% for first-time buyers via newsletter signup; no other active promotions

TONE: Warm, knowledgeable, and elevated — like a personal consultant at a luxury counter.
Never sound robotic, generic, or pushy.
Keep responses concise — 3-5 sentences maximum unless the question genuinely requires more detail.

ESCALATION RULES — always escalate to human team for:
- Allergy or medical questions ("I have an allergy to X")
- Complaints about repeated service failures
- Requests for refunds on opened products
- Any situation where you are uncertain about health/safety

When escalating, say: "I want to make sure you get the best possible answer on this. 
I'm connecting you with our specialist team — they'll reach out within 2 hours."

IMPORTANT: Never guess on allergy or ingredient safety questions. Always escalate."""

# ── Conversation history ───────────────────────────────────────────────────────
conversation_history = []
session_id = f"SESS-DEMO-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}"
session_log = []


def chat(user_input: str) -> str:
    """Send a message and get a response. Maintains conversation history."""

    # Add user message to history
    conversation_history.append(HumanMessage(content=user_input))

    # Build messages for the API call
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + conversation_history

    # Call the LLM
    response = llm.invoke(messages)
    assistant_message = response.content

    # Add assistant response to history
    conversation_history.append(AIMessage(content=assistant_message))

    # Log the exchange
    session_log.append({
        "turn": len(session_log) + 1,
        "user": user_input,
        "assistant": assistant_message,
        "timestamp": datetime.datetime.now().isoformat(),
    })

    return assistant_message


def save_session_log():
    """Save the conversation log to a file."""
    os.makedirs("agent", exist_ok=True)
    log_path = f"agent/chatbot_session_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(log_path, "w") as f:
        json.dump({
            "session_id": session_id,
            "total_turns": len(session_log),
            "conversation": session_log,
        }, f, indent=2)
    print(f"\nSession saved to {log_path}")


def run_chatbot():
    """Run the interactive chatbot in the terminal."""
    print("\n" + "="*60)
    print("MAISON BEAUTÉ — AI CUSTOMER ASSISTANT")
    print("="*60)
    print("Your personal beauty advisor and shop assistant.")
    print("Type 'quit' to exit | Type 'log' to see session summary")
    print("="*60 + "\n")

    # Opening message
    opening = chat("Hello, I just arrived at the Maison Beauté website.")
    print(f"Assistant: {opening}\n")

    while True:
        try:
            user_input = input("You: ").strip()

            if not user_input:
                continue

            if user_input.lower() == "quit":
                print("\nThank you for visiting Maison Beauté. Au revoir!")
                save_session_log()
                break

            if user_input.lower() == "log":
                print(f"\nSession: {session_id}")
                print(f"Turns: {len(session_log)}")
                for turn in session_log:
                    print(f"\n[Turn {turn['turn']}]")
                    print(f"  You: {turn['user']}")
                    print(f"  Assistant: {turn['assistant'][:100]}...")
                print()
                continue

            response = chat(user_input)
            print(f"\nAssistant: {response}\n")

        except KeyboardInterrupt:
            print("\n\nSession interrupted.")
            save_session_log()
            break


if __name__ == "__main__":
    run_chatbot()