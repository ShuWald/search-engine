Join Discord Server

Configure `Data` directory to contain provided assignment folders `ANALYST` and `DEV`

## Runnable Files
### `index_create`
Creates a search index over the specified directories.

**Usage**
```
python index_create <index_file> [data_directory ...] [-f]
```
**Parameters**\
`<index_file>` — Output index path (must end in `.index`).\
`[data_directory ...]` — Directories containing files to index.\
`-f` — Overwrite an existing index.

Files in `DEV`:
-\ 42494 files
~ 377.72 MB largest file size


## Running Test Queries: 
```
python script_test_queries.py <index> <text file>
```
Where `<index>` is the path to the index file
And `<text file>` is the path to the text file, currently `test_queries.txt`
### `index_query`
Performs a hard-match query against an existing index.

**Usage**
```
python index_query <index_file> [word ...]
```
**Parameters**\
`<index_file>` — Path to an `.index` or `.invert` file.\
`[word ...]` — Keywords to search for.

### `search_query.py`
Searches the index and supports interactive queries.

**Usage**
```
python search_query.py <index_file> [query ...] [-n N] [-q]
```
**Parameters**\
`<index_file>` — Path to an `.index` or `.invert` file.\
`[query ...]` — Search queries to execute.\
`-n N` — Maximum results to display (default: 5).\
`-q` — Disable interactive mode.

### `web_server.py`
Starts the web application using the specified index.

**Usage**
```
python web_server.py <index_file>
```
**Parameters**\
(Before running, update the `MODEL` variable in `local_model.py` with your Ollama model.)\
`<index_file>` — Path to the index file.


## Running Test Queries: 
```
python script_test_queries.py <index> <text file>
```
Where `<index>` is the path to the index file
And `<text file>` is the path to the text file, currently `test_queries.txt`
