from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode,tools_condition

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun

from typing import TypedDict, Annotated
from pydantic import BaseModel,Field

import json 

llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash",temperature=0.0)
embedding_model = HuggingFaceEmbeddings(model = "sentence-transformers/all-MiniLM-l6-v2")

pdf_path = "att_all_need.pdf"
loader =PyPDFLoader(pdf_path)
docs = loader.load()

chunker=RecursiveCharacterTextSplitter(chunk_size=1000,chunk_overlap=100)
chunks = chunker.split_documents(docs)

path="./vector_store"
vector_store = Chroma(
    embedding_function = embedding_model,
    collection_name="rag_chroma_2",
    persist_directory=path
)

vector_retriever = vector_store.as_retriever(search_type="similarity",search_kwargs={"k:4"})

@tool
def rag(query:str) ->dict:
    """
    This tool retrieves the relevant documents based on the query given to it.
    use this tool when the user asks factual or relevant questions 
    that might be answered from the stored document.
    """
    
    result = vector_retriever.invoke(query)
    context = [doc.page_content for doc in result]
    metadata = [meta.metadata for meta in result]
    
    return {
        "query":query,
        "context":context,
        "metadata":metadata
    }
    
search_tool = DuckDuckGoSearchRun()   

tools = [rag,search_tool]

llm_with_tools = llm.bind_tools(tools)

class chat_state(TypedDict):
    messages : Annotated[list[BaseMessage],add_messages]

def ai_assistant(state:chat_state):
    query=state["messages"]
    ai_response = llm_with_tools.invoke(query)
    print("="*50)
    print("ai assistant response is: ",ai_response)
    print("="*50)
    return {
        **state,
        "messages":[ai_response]
    }
    
class grade_document(BaseModel):
    grade_score :str= Field(description="relevance check: 'yes' or 'no' ")

def grade_documents(state:chat_state):
    print("===================inside the grade documents node")
    
    llm_with_structured_output = llm.with_structured_output(grade_document)
    prompt=PromptTemplate(
        template="""
        you are a grader deciding whether the documents given is related to the given query or not.
        - here is the document: {context}
        - here is the query: {query}
        
        ANswer only in valid JSON:
        {{"grade_score":"yes"}} or {{"grade_score":"no"}}
        """,
        input_variables = ["context","query"]
    )

    chain= prompt | llm_with_structured_output
    tool_context = json.loads(state["messages"][-1].content)
    context = " ".join(tool_context["context"])
    query=tool_context["query"]
    
    grade_score = chain.invoke({"context":context,"query":query})
    print("=======================grade score is==================: ",grade_score)
    grade_score = json.loads(grade_score.content)
    grade_score = grade_score["grade_score"]
    if grade_score== "yes":
        print("=======relevant============")
        return "generate_output"

    else:
        return "rewrite_query"
    
    
graph = StateGraph(chat_state)
graph.add_node(ai_assistant)