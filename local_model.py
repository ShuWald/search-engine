from langchain_ollama import ChatOllama


MODEL = "gemma4" # Specify Ollama model here
TEMPERATURE = 0.3

PROMPT = """Summarize the following results in a concise and clear manner:"""

llm = ChatOllama(model=MODEL, temperature=TEMPERATURE)

def summarize_results(results: dict) -> str:
    if results is None or MODEL is None:
        return None
    response = llm.invoke(f"{PROMPT}\n{results}")
    return response.content

