import json

from nltk import PorterStemmer, word_tokenize
from .index import Index
from pagerank import pagerank
from GraphGeneration import get_graph, get_ID

class Search:
    def __init__(self, file):
        self.index = Index(file)
        self.stemmer = PorterStemmer()
        with open("pagerank.json", "r", encoding="utf-8") as file:
            self.R = {int(k): float(v) for k, v in json.load(file).items()}

    def search(self, query):
        toks = word_tokenize(query)
        syms = [self.stemmer.stem(tok) for tok in toks]
        url_scores = self.index.query(syms)
        urls = [url for url, _ in url_scores]
        urls.sort(
            key=lambda url: self.R.get(get_ID(url), 0),
            reverse=True
        )
        return urls

    # Function responsible for fetching site contents given urls
    def placeholder_function(self, results: list[str]) -> dict:
        return {url: "Not Implemented" for url in results}
