
from langchain_ollama import ChatOllama
from langchain_text_splitters import RecursiveCharacterTextSplitter


MODEL = "gemma4"
TEMPERATURE = 0.3

PROMPT = """
Summarize the following webpage content in a concise and clear manner.
Preserve important facts, figures, names, and relevant details.
Avoid unnecessary repetition.
"""

llm = ChatOllama(
    model=MODEL,
    temperature=TEMPERATURE,
    num_ctx=16384
)
PROMPT = """Summarize the following results in a concise and clear manner:"""

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=8000,
    chunk_overlap=500,
    separators=["\n\n", "\n", ". ", " ", ""]
)

def summarize_results(results: dict) -> str:
    if results is None or MODEL is None:
        return None
    response = llm.invoke(f"{PROMPT}\n{results}")
    return response.content

def summarize_results(results: dict) -> str:
    if results is None or MODEL is None:
        return None
    content = str(results)
    chunks = text_splitter.split_text(content)
    summaries = []
    for chunk in chunks:
        response = llm.invoke(f"{PROMPT}\n{chunk}")
        summaries.append(response.content)
    final_response = llm.invoke(
        f"""
        Combine the following partial summaries into one
        concise and coherent summary.

        Remove duplicate information while preserving
        important facts and details.

        Summaries:
        {summaries}
        """
    )
    return final_response.content

