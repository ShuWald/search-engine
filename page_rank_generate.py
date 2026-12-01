from pagerank import pagerank
from GraphGeneration import get_graph
import json

if __name__ == '__main__':
   
    with open("pagerank.json", "w", encoding="utf-8") as file:
        print("getting graph dictionaryu")
        R = pagerank(get_graph())
        print("graph dictionary obtained")
        json.dump(R, file)
