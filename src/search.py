from nltk import PorterStemmer, word_tokenize
from .index import Index
from pagerank import pagerank
from GraphGeneration import get_graph, get_ID

class Search:
    def __init__(self, file):
        self.index = Index(file)
        self.stemmer = PorterStemmer()
        self.R = pagerank(get_graph())
        with open("logs/pagerank_file.log", "w") as f:
            f.write(f"PageRank sample: {list(self.R.items())[:10]}\n")
            f.write(f"Document URL sample: {list(self.index.doc_urls.items())[:10]}\n")

    def search(self, query):
        toks = word_tokenize(query)
        syms = [self.stemmer.stem(tok) for tok in toks]
        url_scores = self.index.query(syms)
        urls = [url for url, _ in url_scores]
        urls.sort(
            key=lambda url: self.R.get(get_ID(url), 0),
            reverse=True
        )
        # Log the top 25 URLs and their PageRank scores to the log file.
        for url in urls[:25]:
            pagerank = self.R.get(get_ID(url), 0)
            with open("logs/pagerank_file.log", "a") as f:
                f.write(f"{url}: PageRank {pagerank}\n")
        return urls

    # Function responsible for fetching site contents given urls
    def placeholder_function(self, results: list[str]) -> dict:
        return {url: "Not Implemented" for url in results}
