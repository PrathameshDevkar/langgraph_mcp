from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from pydantic import BaseModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
# from langgraph.checkpoint.postgres import PostgresSaver
# import psycopg

from langchain_ollama import ChatOllama
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from langgraph.prebuilt import tools_condition, ToolNode
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
import requests

app=FastAPI()

llm=ChatOllama(model='llama3.1')

#==========================tools=====================================
search_tool=DuckDuckGoSearchRun()

@tool
def calculator(a:float, b:float,operation:str)->dict:
    """
    perform a basic arithematic operations on given two numbers.
    Supported operations: add, subtract
    """
    try:
        if operation=="add":
            result= a+b
        elif operation=='subtract':
            result=a-b
        else:
            return {"error":f"Unsupported operation- {operation}"}
        
        return {"first_num":a,"second_num":b,"operation":operation,"result":result}
    except Exception as e:
        print("error in executing the calculator tool",e)
        
@tool
def conversion_factor(base_currency:str, target_currency:str) ->float:
    "this function return the conversion factor between the provided base currency and target currency"
    url= f"https://v6.exchangerate-api.com/v6/263dc04f225d2412caa6c2e3/pair/{base_currency}/{target_currency}"
    response= requests.get(url)
    print("response of conversion factor is",response)
    return response.json()    
        
tools=[search_tool,calculator,conversion_factor]

llm_with_tools=llm.bind_tools(tools)

class chat_state(TypedDict):
    messages: Annotated[list[BaseMessage],add_messages]

def chatbot(state:chat_state):
    messages=state['messages']
    # print("*"*20)
    # print("normal mes is",messages)
    # print("*"*20)

    result=llm_with_tools.invoke(messages)
    # print("*"*20)

    # print("ai message is ",result)
    # print("*"*20)
    return {'messages':[result]}

tool_node=ToolNode(tools)

conn=sqlite3.connect(database="database_1",check_same_thread=False) 
checkpointer=SqliteSaver(conn=conn)
# conn=psycopg.connect(
#     "postgresql://langgraph_user:langgraph%40123@localhost:5432/langgraph_db",
#     autocommit=True
# )
# checkpointer=PostgresSaver(conn=conn)
# checkpointer.setup()

graph=StateGraph(chat_state)

graph.add_node('chatbot',chatbot)
graph.add_node("tools",tool_node) #the node name of the ToolNode must always be tools
#because the tools_condition return internally as tools or END

graph.add_edge(START,'chatbot')
graph.add_conditional_edges('chatbot',tools_condition)
graph.add_edge("tools","chatbot")
graph.add_edge('chatbot',END)

workflow=graph.compile(checkpointer=checkpointer)

# result=workflow.invoke({"messages":[HumanMessage(content="what is 2+2?")]})
# print("*"*20)

# print(result)

#===================API BASE======================================
class chatRequest(BaseModel):
    message:str
    thread_id:str
     
#=====================api endpoint=========================================
@app.post("/chat")
async def chat_response(state:chatRequest):
    user_query=state.message
    config={"configurable":{"thread_id":state.thread_id}}
    
    def gen_response():
        for message,metadata in workflow.stream(
            {"messages":[HumanMessage(content=user_query)]},
            config=config,
            stream_mode='messages'
        ):
    
            if isinstance(message,AIMessage):
                print("*"*20)
                print("type message is",type(message.content))
                print("*"*20)
                yield message.content
    
    return StreamingResponse(gen_response(),media_type="text/plain")
    
@app.post("/get_thread")
async def get_messages(state:chatRequest):
    thread_id=state.thread_id
    thread_messages=workflow.get_state(config={"configurable":{"thread_id":thread_id}})
    if thread_messages.values=={}:
        return {"resultt":''}
    else:
        return {"resultt":thread_messages.values['messages']}
    
@app.get("/threads")
async def send_thread_ids():
    all_threads=set()
    checkpointer=SqliteSaver(conn=conn)
    for checkpointer in checkpointer.list(None):
        all_threads.add(checkpointer.config['configurable']['thread_id'])
    print("===============threads list is==================",all_threads)
    return {"threads_list":list(all_threads)}
    
    
    
    
    
    
    
    
    # def event_generator():
    #     for message,metadata in workflow.stream(
    #         {"messages":[HumanMessage(content=user_query)]},
    #         config=config,
    #         stream_mode="messages"
    #     ):
    #         if message.content:
    #             yield message.content
    
    # return StreamingResponse(event_generator(),media_type="text/plain")

"""
1️⃣ event_generator()

Python generator

Yields small chunks of text

Not the full response

2️⃣ yield message.content

Sends data immediately to client

No buffering

No waiting for completion

3️⃣ StreamingResponse

Keeps HTTP connection open

Sends chunks as they arrive

Ends when generator finishes"""