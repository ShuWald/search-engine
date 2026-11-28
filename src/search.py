from nltk import PorterStemmer, word_tokenize
from .index import Index

class Search:
    def __init__(self, file):
        self.index = Index(file)
        self.stemmer = PorterStemmer()

    def search(self, query):
        toks = word_tokenize(query)
        syms = [self.stemmer.stem(tok) for tok in toks]
        urls = self.index.query(syms)
        return urls

    # Function responsible for fetching site contents given urls
    def placeholder_function(self, results: list[int]) -> dict:
        return {url: "Not Implemented" for url, scores in results}
