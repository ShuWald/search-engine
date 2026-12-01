import json

from nltk import PorterStemmer, word_tokenize
from .index import Index
from pagerank import pagerank
from GraphGeneration import get_graph, get_ID
import heapq
from content_retriever import ContentRetriever

class Search:
    def __init__(self, file):
        self.index = Index(file)
        self.stemmer = PorterStemmer()
        self.content_retriever = ContentRetriever()
        with open("pagerank.json", "r", encoding="utf-8") as file:
            self.R = {int(k): float(v) for k, v in json.load(file).items()}
            

    def search(self, query, k = 10, alpha = .75):
        toks = word_tokenize(query)
        syms = [self.stemmer.stem(tok) for tok in toks]
        scored_urls = self.index.soft_conjunction_ranking(syms, k = 200, contain_scores = True)
        if not scored_urls:
            return []  

        max_tfidf = 0
        for url, tfidf in scored_urls:
            if max_tfidf < tfidf:
                max_tfidf = tfidf
        if max_tfidf == 0:
            max_tfidf = 1

        prs = {}
        max_pr = 0

        for url, tfidf in scored_urls:
            pr = self.R.get(get_ID(url), 0)
            prs[url] =pr

            if max_pr < pr:
                max_pr = pr

        if max_pr == 0: 
            max_pr = 1

        aggregate = []
        for url, tfidf in scored_urls:
            norm_tfidf = tfidf/max_tfidf
            norm_pr = prs[url] / max_pr

            aggregate_score = alpha * norm_tfidf + (1-alpha)*norm_pr
            aggregate.append((aggregate_score, url))

        topk = heapq.nlargest(k, aggregate)
        urls = []
        for aggregate_score, url in topk:
            urls.append(url)
        return urls

    # Function responsible for fetching site contents given urls
    def retrieve_contents(self, results: list[str]) -> dict[str, str | None]:
        return {
            url: self.content_retriever.get_content(url)
            for url in results
        }
