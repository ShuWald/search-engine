

from src.search import Search
import sys 
import time

# python script_test_queries.py index/dev.index query.txt

index_path = sys.argv[1]
query_text_path = sys.argv[2]

search = Search(index_path)
with open(query_text_path, encoding = "utf-8") as f:
    for line in f: 
        query = line.strip()
        if(query) == "":
            continue
        start = time.perf_counter()
        results = search.search(query)
        end = time.perf_counter()

        convert_time = (end - start)*1000
        print(f"query: {query}, {convert_time:.2f} ms")
        for result in results[:5]:
            print(result) 

