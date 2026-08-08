from llm import llm

from tools import web_search, scrape_url

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser



writer_prompt = ChatPromptTemplate.from_messages([
    ("system" , "You are a professional research analyst and technical writer."),
    ("human" , """
     You will write a structured research report.
     Topic : {topic} 
     Research Data : {research}
     Format strictly:-
     1. Introduction
     2. Key Findings (minimum 3 points)
     3. Analysis
     4. Conclusion
     5. Sources (list URLs clearly)

     Be detailed, factual and professional.
     """)
])

writer_chain = writer_prompt | llm | StrOutputParser()



critic_prompt = ChatPromptTemplate.from_messages([
    ("system" , "You are a strict AI research evaluator. Focus on accuracy, depth, and clarity."),
    ("human" , """
     Evaluate this research report : {report}
     Return EXACT format:
     Score: X/10
     Strengths:
     - point 1
     - point 2
     
     Improvements:
     - point 1
     - point 2
     
     Verdict: One clear sentence summary.
     """)
])

critic_chain = critic_prompt | llm | StrOutputParser()




def extract_urls(search_text: str):
    """
    Extract URLs from web_search output safely.
    """
    urls = []

    for line in search_text.split("\n"):
        if line.strip().startswith("URL:"):
            url = line.replace("URL:", "").strip()
            if url and url != "No URL":
                urls.append(url)

    return urls






def run_research_pipeline(topic: str) -> dict:
    """
    Full AI Research Pipeline:
    1. Web Search
    2. URL Extraction
    3. Web Scraping
    4. Report Generation
    5. Critic Review
    """

    state = {}

    try:
        search_results = web_search.invoke(topic)
        state["search"] = search_results
    except Exception as e:
        state["search"] = f"[ERROR] Search failed: {str(e)}"


    urls = extract_urls(state["search"])[:3]  # limit for safety


    scraped_chunks = []

    for url in urls:
        try:
            content = scrape_url.invoke(url)
            scraped_chunks.append(f"URL: {url}\nCONTENT:\n{content}")
        except Exception as e:
            scraped_chunks.append(f"URL: {url}\nERROR: {str(e)}")

    state["scraped"] = "\n\n".join(scraped_chunks)


    research_blob = f"""
    SEARCH RESULTS : {state['search']}
    SCRAPED CONTENT : {state['scraped']}
    """


    try:
        report = writer_chain.invoke({
            "topic": topic,
            "research": research_blob
        })
        state["report"] = report

    except Exception as e:
        state["report"] = f"[ERROR] Writing failed: {str(e)}"


    try:
        review = critic_chain.invoke({"report": state["report"]})
        state["review"] = review

    except Exception as e:
        state["review"] = f"[ERROR] Review failed: {str(e)}"


    return {
        "topic": topic,
        "search": state.get("search", ""),
        "scraped": state.get("scraped", ""),
        "report": state.get("report", ""),
        "review": state.get("review", ""),
    }



if __name__ == "__main__":
    topic = input("\n Enter a research topic :- ")
    result = run_research_pipeline(topic)
    for i in result:
        print(f"{i} : {result[i]}")