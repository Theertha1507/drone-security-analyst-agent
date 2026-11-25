"""OPTIONAL: LLM fallback for open-ended questions. Needs `pip install anthropic` + ANTHROPIC_API_KEY.
Not exercised by the test-suite."""
import os


def make_llm(model="claude-sonnet-4-6"):
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    def ask(question: str, context: str) -> str:
        r = client.messages.create(model=model, max_tokens=400,
                                   messages=[{"role": "user", "content": f"Security log context: {context}\nQuestion: {question}"}])
        return r.content[0].text
    return ask
