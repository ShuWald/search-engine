from flask import Flask
from flask import request, jsonify
from markupsafe import escape
import json
from src.search import Search
from local_model import summarize_results
from argparse import ArgumentParser


web_server = Flask(__name__)
@web_server.route("/")
def DisplaySearch(): 
    page = """
    <form>
    <label for="site-search"> Search ICS: </label>
    <input type = "search" id = "site-search" name = "user_query"/>
    <button>Search</button>
    </form>
    """
    user_query = request.args.get('user_query', '')
    results = None

    if user_query:
        page += "displaying results for: " + str(escape(user_query)) + "<br>"

        results = search.search(user_query)
        if not results:
            page+=f"No results for {escape(user_query)}"
            return page
        top_results = results[:5]

        # AI Summary Section, make it slightly distinct compared to search results
        page += '<section id="summary" style="margin: 1em 0; padding: 1em; border: 1px solid;">'
        page += '<h2>Summary</h2>'
        page += f'<div id="summary-response" data-results="{escape(json.dumps(top_results))}">Generating summary...</div></section>'

        # Put the top results below the summary
        for result in top_results:
            page += f'<a href = "{result}">{result}</a><br>'

        # Inject async script to load AI summary only after generation
        page += '''<script>
        (async () => {
            const summary = document.getElementById("summary-response");

            try {
                const response = await fetch("/summarize", {
                    method: "POST",
                    headers: {"Content-Type": "application/x-www-form-urlencoded"},
                    body: new URLSearchParams({
                        results: summary.dataset.results
                    })
                });
                const data = await response.json();
                if (!response.ok) {
                    throw new Error(data.error || "Summary request failed");
                }
                summary.textContent = data.summary;
            } catch (error) {
                summary.textContent = "Unable to generate a summary.";
            }
        })();
        </script>'''

    return page  


@web_server.route("/summarize", methods=["POST"])
def Summarize():
    results = json.loads(request.form.get("results", "[]"))
    site_contents = search.placeholder_function(results)
    summary = summarize_results(site_contents)
    if summary is None:
        return jsonify(error="Summary generation is not configured."), 500
    return jsonify(summary=str(summary))


if __name__ == "__main__":
    parser = ArgumentParser(description="Start the web server using the specified index.")
    parser.add_argument("index")
    args = parser.parse_args()
    search = Search(args.index)

    # Debug = true for now
    web_server.run(debug=True)