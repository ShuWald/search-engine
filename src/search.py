import json

from nltk import PorterStemmer, word_tokenize
from .index import Index
from pagerank import pagerank
from GraphGeneration import get_graph, get_ID

IFIDF_WEIGHT = 1
PAGERANK_WEIGHT = 2*(10**4)

class Search:
    def __init__(self, file):
        self.index = Index(file)
        self.stemmer = PorterStemmer()
        with open("pagerank.json", "r", encoding="utf-8") as file:
            self.R = {int(k): float(v) for k, v in json.load(file).items()}

    def search(self, query, k = 10, alpha = .75):
        toks = word_tokenize(query)
        syms = [self.stemmer.stem(tok) for tok in toks]
        urls = self.scoring_function(syms)
        return urls

    def scoring_function(self, syms):
        tfidf = self.index.soft_conjunction_ranking(syms)
        urls = [url for url in tfidf.keys()]
        urls.sort(
            key=lambda url: self.return_scores(
                url,
                tfidf.get(url, 0),
                self.R.get(get_ID(url), 0)
            ),
            reverse=True
        )
        return urls

    def return_scores(self, url, tfidf, pagerank):
        with open("logs/combined.log", "a", encoding="utf-8") as file:
            file.write(f"For url: {url}")
            file.write(f"tfidf: {tfidf}, pagerank: {pagerank}\n")
        return (IFIDF_WEIGHT * tfidf) + (PAGERANK_WEIGHT * pagerank)


    # Function responsible for fetching site contents given urls
    def placeholder_function(self, results: list[str]) -> dict:
        return {url: "Not Implemented" for url in results}
