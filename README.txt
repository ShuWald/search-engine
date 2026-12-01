# ShuWald Search Engine

## Setup

1. Python dependencies: `pip install -r requirements.txt`

2. For the punkt tokenizer, you may need to run the following script in Python:
```
import nltk

nltk.download('punkt_tab')
```

3. For AI features, install Ollama.

## Setting up the search engine

1. Create the index.
> python index_create.py directory/file.index Data/DEV

**Parameters**\
`<index_file>` — Output index path (must end in `.index`).\
`[data_directory ...]` — Directories containing files to index.\
`-f` — Overwrite an existing index.

2. Create the pagerank support files.
> run GraphGeneration.py to get a graph.txt (provided in this repo, and is this unneeded)
> run page_rank_generate.py to get a pagerank.json file containing document ID's and their respective pagerank values
Command Line:
% python3 GraphGeneration.py (UNNEEDED AS graph.txt is provided)
% python3 page_rank_generate.py
NOTE: ensure no file is named graph.txt within the directory for this project


3. Search the index - either commandline arguments or interactively.

```
python search_query.py directory/file.index [query ...] [-n N] [-q]
```
**Parameters**\
`<index_file>` — Path to an `.index` or `.invert` file.\
`[query ...]` — Search queries to execute.\
`-n N` — Maximum results to display (default: 5).\
`-q` — Disable interactive mode.

## Some additional scripts

### `index_query`
Performs a hard-match query against an existing index.

**Usage**
```
python index_query <index_file> [word ...]
```
**Parameters**\
`<index_file>` — Path to an `.index` or `.invert` file.\
`[word ...]` — Keywords to search for.

### `web_server.py`
Starts the web application using the specified index.

**Usage**
```
python web_server.py <index_file>
```
**Parameters**\
(Before running, update the `MODEL` variable in `local_model.py` with your Ollama model.)\
`<index_file>` — Path to the index file.
