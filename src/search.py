from nltk import PorterStemmer, word_tokenize
from .index import Index
from pagerank import pagerank
from GraphGeneration import get_graph

class Search:
    def __init__(self, file):
        self.index = Index(file)
        self.stemmer = PorterStemmer()
        self.R = pagerank(get_graph())
        with open("stuff/pagerank_file.txt", "w") as f:
            f.write(f"PageRank sample: {list(self.R.items())[:10]}\n")
            f.write(f"PageRank keys: {type(next(iter(self.R.keys())))}\n")
            f.write(f"PageRank IDs: {list(self.R.keys())[:10]}\n")
            f.write(f"Document IDs: {list(self.index.doc_urls.keys())[:10]}\n")
            f.write(f"Matching IDs: {len(set(self.R.keys()) & set(self.index.doc_urls.keys()))}\n")

    def search(self, query):
        toks = word_tokenize(query)
        syms = [self.stemmer.stem(tok) for tok in toks]
        url_scores = self.index.query(syms)
        urls = [url for url, _ in url_scores]
        urls.sort(
            key=lambda url: self.R.get(next((i for i, u in self.index.doc_urls.items() if u == url), -1), 0),
            reverse=True
        )
        for url in urls:
            with open("stuff/pagerank_file.txt", "a") as f:
                f.write(f"{url}: PageRank {self.R.get(next((i for i, u in self.index.doc_urls.items() if u == url), -1), 0)}\n")
        return urls

    # Function responsible for fetching site contents given urls
    def placeholder_function(self, results: list[str]) -> dict:
        return {url: "Not Implemented" for url in results}
