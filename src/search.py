from nltk import PorterStemmer, word_tokenize
from .index import Index

class Search:
    def __init__(self, file):
        self.index = Index(file)
        self.stemmer = PorterStemmer()

    def search(self, query):
        toks = word_tokenize(query)
        syms = [self.stemmer.stem(tok) for tok in toks]
        urls = self.index.soft_conjunction_ranking(syms)
        return urls
