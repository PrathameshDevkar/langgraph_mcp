from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_google_genai import ChatGoogleGenerativeAI

from psycopg_pool import AsyncConnectionPool

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from contextlib import asynccontextmanager

from typing import TypedDict, Annotated
from pydantic import BaseModel

from dotenv import load_dotenv

load_dotenv()

class chat_state(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

class chatRequest(BaseModel):
    message: str
    thread_id: str

SERVER = {"multi_work": {
    "transport": "stdio",
    "command": r"C:\Users\Prathamesh\prathamesh\LangGraph_mcp\langgraph_env\Scripts\python.exe",
    "args": ["C:/Users/Prathamesh/prathamesh/LangGraph_mcp/chatbot_ui/backend/backend_mcp_server.py"]
}}

DB_URL = "postgresql://langgraph_user_2:langchain123@localhost:5432/langgraph_asyncpostgressaver_1"

# llm = ChatOllama(model="llama3.1",temperature=0.0)
llm = ChatGoogleGenerativeAI(
    model = "gemini-2.0-flash",
    temperature=0.0
)

async def build_graph(tools):
    
    llm_with_tools = llm.bind_tools(tools)
    
    async def chatbot(state:chat_state):
        message = state["messages"]
        # print("&"*50)
        # print("message insde the chatbot node is",message)
        # print("&"*50)
        result =  await llm_with_tools.ainvoke(message)
        # print("&"*50)
        # print("result inside the chatnode is",result)
        # print("&"*50)
        return {"messages":[result]}
    
    tool_node=ToolNode(tools)
    
    graph = StateGraph(chat_state)
    graph.add_node("chatbot",chatbot)
    graph.add_node("tools",tool_node)
    graph.add_edge(START,"chatbot")
    graph.add_conditional_edges("chatbot",tools_condition)
    graph.add_edge("tools","chatbot")
    graph.add_edge("chatbot",END)
    
    return graph

@asynccontextmanager
async def lifespan(app:FastAPI):
    pool=AsyncConnectionPool(
        conninfo=DB_URL,
        min_size=1,
        max_size=20,
        open=False
    )
    
    await pool.open()
    app.state.pool=pool
    
    client=MultiServerMCPClient(SERVER)
    tools = await client.get_tools()
    
    app.state.graph=await build_graph(tools)
    
    async with pool.connection() as conn:
        await conn.set_autocommit(True)
        saver=AsyncPostgresSaver(conn)
        await saver.setup()
        
    print("start up complete")
    
    yield
    
    await pool.close()
    # await client.aclose()
    
app = FastAPI(lifespan=lifespan)#lifespan startup runs exactly once per server process.
    
@app.post("/chat")
async def chat_response(req:chatRequest):
    user_query = req.message
    # print("*"*50)
    # print("user_query is",user_query)
    # print("*"*50)
    config = {"configurable":{"thread_id":req.thread_id}}
    
    async with app.state.pool.connection() as conn:
        checkpointer = AsyncPostgresSaver(conn)
        workflow = app.state.graph.compile(checkpointer = checkpointer)  
    
        async def gen_response():
            async for message,metadata in workflow.astream(
                {"messages":[HumanMessage(content=user_query)]},
                config = config,
                stream_mode="messages"
            ):
                if isinstance(message,ToolMessage):
                    continue
                
                elif isinstance(message,AIMessage):
                    if not message.content:
                        continue
                    yield message.content
                else:
                    continue

        return StreamingResponse(gen_response(),media_type="text/plain")

@app.post("/get_thread")
async def get_messages(req:chatRequest):
    print("&"*50)
    print("inside the get thread")
    print("&"*50)
    thread_id = req.thread_id
    config={"configurable":{"thread_id":thread_id}}
    async with app.state.pool.connection() as conn:
        checkpointer = AsyncPostgresSaver(conn)
        workflow = app.state.graph.compile(checkpointer = checkpointer)  
        thread_state = await workflow.aget_state(config=config)
        print("^"*30)
        print("thread state is",thread_state)
        if not thread_state.values:
            print("&"*50)
            print("========no thread state======")
            print("&"*50)
            return {"result":""}
        return {"result":thread_state.values["messages"]}

@app.get("/threads")
async def get_threads_list():
    async with app.state.pool.connection() as conn:
        checkpointer = AsyncPostgresSaver(conn)
        all_threads=set()
        
        async for checkpoint_tuple in checkpointer.alist(None):
            t_id = checkpoint_tuple.config["configurable"].get("thread_id")
            if t_id:
                all_threads.add(t_id)
        return {"threads_list":list(all_threads)}
