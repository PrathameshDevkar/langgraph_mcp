# import sys
# import asyncio
# from contextlib import asynccontextmanager
# from typing import TypedDict, Annotated

# from fastapi import FastAPI
# from pydantic import BaseModel

# from psycopg_pool import AsyncConnectionPool

# from langgraph.graph import StateGraph, START, END, MessagesState
# from langgraph.graph.message import add_messages
# from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
# from langgraph.prebuilt import tools_condition, ToolNode

# from langchain_ollama import ChatOllama
# from langchain_core.messages import HumanMessage, BaseMessage, SystemMessage

# from langchain_mcp_adapters.client import MultiServerMCPClient

# import uvicorn 
    
# DB_URL = "postgresql://langgraph_user_2:langchain123@localhost:5432/test_postgres_1"

# llm = ChatOllama(model="llama3.1")


# # ----------------------------
# # MCP Servers config (your config)
# # ----------------------------
# SERVERS = {
#     "multi_work": {
#         "command": r"C:\Users\Prathamesh\prathamesh\LangGraph_mcp\langgraph_env\Scripts\python.exe",
#         "transport": "stdio",
#         "args": [
#             r"C:\Users\Prathamesh\prathamesh\LangGraph_mcp\chatbot_ui\backend\backend_mcp_server.py"
#         ],
#     }
# }


# # ----------------------------
# # LangGraph state
# # ----------------------------
# class ChatState(TypedDict):
#     messages: Annotated[list[BaseMessage], add_messages]


# # ----------------------------
# # Build graph using tools (function)
# # ----------------------------
# def build_graph(tools):
#     """
#     Create a graph that uses:
#     - chatbot node (LLM with tools)
#     - tools node (ToolNode)
#     - conditional routing via tools_condition
#     """
#     llm_with_tools = llm.bind_tools(tools)
#     tool_node = ToolNode(tools)

#     async def chatbot(state: ChatState):
#         messages = state["messages"]
#         print("*"*50)
#         print("messages are",messages)
#         print("*"*50)
#         result = await llm_with_tools.ainvoke(messages)
#         return {"messages": [result]}

#     graph = StateGraph(ChatState)
#     graph.add_node("chatbot", chatbot)
#     graph.add_node("tools", tool_node)

#     graph.add_edge(START, "chatbot")
#     graph.add_conditional_edges("chatbot", tools_condition)
#     graph.add_edge("tools", "chatbot")
#     graph.add_edge("chatbot", END)

#     return graph


# # ----------------------------
# # FastAPI lifespan (startup/shutdown)
# # ----------------------------
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # 1) Create DB pool ONCE
#     pool = AsyncConnectionPool(
#         conninfo=DB_URL,
#         min_size=1,
#         max_size=10,
#         open=False,
#     )
#     await pool.open()
    
#     app.state.pool = pool

#     # 2) Load MCP tools ONCE
#     client = MultiServerMCPClient(SERVERS)
#     tools = await client.get_tools()

#     app.state.mcp_client = client
#     app.state.tools = tools

#     # 3) Build graph ONCE using MCP tools
#     app.state.graph = build_graph(tools)

#     # 4) Ensure checkpoint tables exist ONCE
#     async with pool.connection() as conn:
#         saver = AsyncPostgresSaver(conn)
#         await saver.setup()

#     print("✅ Startup complete: MCP tools loaded + Postgres pool ready + checkpoints ensured")

#     yield

#     # Shutdown
#     await pool.close()
#     print("🛑 Shutdown complete: Postgres pool closed")


# app = FastAPI(lifespan=lifespan)


# # ----------------------------
# # API schema
# # ----------------------------
# class ChatRequest(BaseModel):
#     thread_id: str
#     message: str


# @app.post("/chat")
# async def chat(req: ChatRequest):
#     """
#     Every request:
#     - takes a pooled DB connection
#     - creates a checkpointer using that connection
#     - compiles the graph with that checkpointer
#     - runs the workflow with the same thread_id
#     """
#     async with app.state.pool.connection() as conn:
#         checkpointer = AsyncPostgresSaver(conn)

#         workflow = app.state.graph.compile(checkpointer=checkpointer)

#         config = {"configurable": {"thread_id": req.thread_id}}

#         result = await workflow.ainvoke(
#             {"messages": [HumanMessage(content=req.message)]},
#             config=config,
#         )

#         return result


# @app.get("/health")
# async def health():
#     return {
#         "status": "ok",
#         "tools_loaded": len(app.state.tools) if hasattr(app.state, "tools") else 0
#     }

# # ====================================================================================================
from langgraph.graph import StateGraph,START,END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages

from langchain_ollama import ChatOllama
from langchain.tools import tool
from langchain_core.messages import HumanMessage, BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from typing import TypedDict,Annotated

from fastapi.responses import StreamingResponse

import requests

@tool
def calculator(a:float,b:float) -> float:
    """this tool return addition of a and b"""
    return a+b

@tool
def conversion_factor(base_currency:str, target_currency:str) ->float:
    "this function return the conversion factor between the provided base currency and target currency"
    url= f"https://v6.exchangerate-api.com/v6/263dc04f225d2412caa6c2e3/pair/{base_currency}/{target_currency}"
    response= requests.get(url)
    return response.json()["conversion_rate"]


# llm = ChatOllama(model="llama3.1",temperature=0.0)
llm=  ChatGoogleGenerativeAI(model="gemini-2.0-flash",temperature = 0.0)

tools = [calculator,conversion_factor]
llm_with_tools= llm.bind_tools(tools)

class chat_state(TypedDict):
    messages : Annotated[list[BaseMessage],add_messages]

def chatbot(state:chat_state):
    message = state["messages"]
    result = llm_with_tools.invoke(message)
    print("************************************")
    print("state['message'] inside the chatnode is",message)
    print("************************************")
    return {"messages":[result]}

tool_node = ToolNode(tools)

graph=StateGraph(chat_state)
graph.add_node("chatbot",chatbot)
graph.add_node("tools",tool_node)
graph.add_edge(START,"chatbot")
graph.add_conditional_edges("chatbot",tools_condition)
graph.add_edge("tools","chatbot")
graph.add_edge("chatbot",END)

workflow = graph.compile()

result = workflow.invoke({"messages":[HumanMessage(content="what is 4+45?")]})
print(result)
# def gen_response():
#     for message,metadata in workflow.stream(
#         {"messages":[HumanMessage(content="what is 4+45?")]},
#         stream_mode="messages"
#     ):
#         with open(r"chatbot_ui\backend\logs.txt","a+") as f:
#             f.write(str(message))
#             f.write("\n")
#         print("=====================================")
#         print("type of the message is",type(message))
#         print("message inside gen_response is,",message)
#         print("=====================================")
        
# result = StreamingResponse(gen_response(),media_type="text/plain")
# print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
# print("result is",result)
# print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
