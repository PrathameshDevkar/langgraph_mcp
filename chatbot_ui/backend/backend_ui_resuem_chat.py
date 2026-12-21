from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from pydantic import BaseModel
# from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
from langchain_ollama import ChatOllama
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app=FastAPI()

class chat_state(TypedDict):
    messages: Annotated[list[BaseMessage],add_messages]

llm=ChatOllama(model='llama3.1')

def chatbot(state:chat_state):
    messages=state['messages']
    result=llm.invoke(messages)
    return {'messages':[result]}

conn=sqlite3.connect(database="database_1",check_same_thread=False) 
# we kept check_same_thread=False because
# budefault the sqlite searches in teh same thread for the data in which it was created
#and we will work on multiple threads

graph=StateGraph(chat_state)
# checkpointer=InMemorySaver()
checkpointer=SqliteSaver(conn=conn)

graph.add_node('chatbot',chatbot)

graph.add_edge(START,'chatbot')
graph.add_edge('chatbot',END)

workflow=graph.compile(checkpointer=checkpointer)

#API BASE:
class chatRequest(BaseModel):
    message:str
    thread_id:str
        
#api endpoint
@app.post("/chat")
async def chat_response(state:chatRequest):
    user_query=state.message
    config={"configurable":{"thread_id":state.thread_id}}
    
    # result=workflow.invoke(
    #     {"messages":[HumanMessage(content=user_query)]},
    #     config=config
    # )
    # ai_response=result['messages'][-1].content
    # return {"result":ai_response}
    
    def gen_response():
        for message,metadata in workflow.stream(
            {"messages":[HumanMessage(content=user_query)]},
            config=config,
            stream_mode='messages'
        ):
            if message.content:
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