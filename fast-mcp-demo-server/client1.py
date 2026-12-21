# import asyncio
# from langchain_mcp_adapters.client import MultiServerMCPClient
# # from dotenv import load_dotenv
# from langchain_ollama import ChatOllama
# from langchain_core.messages import ToolMessage

# #client starts the local server
# # first give the configuration information of the server to be connect
# SERVERS={
#     'arith':{
#         "transport":"stdio",
#         "command":"uv",
#         "args":[
#             "run",
#             "fastmcp",
#             "run",
#             "C:\\Users\\Prathamesh\\prathamesh\\LangGraph_mcp\\fast-mcp-demo-server\\main.py"
#         ]
#     }
# }
# async def main():
#     client=MultiServerMCPClient(SERVERS)
#     tools=await client.get_tools()
#     tools_dict={}
#     for tool in tools:
#         tools_dict[tool.name]=tool
#     # print(tools_dict)
#     model=ChatOllama(model='llama3.1')
#     llm_with_tools=model.bind_tools(tools)
    
#     prompt="what is the product of 12 and 4?"
    
#     response=await llm_with_tools.ainvoke(prompt)
#     selected_tool=response.tool_calls[0]['name']
#     selected_tool_args=response.tool_calls[0]['args']
#     tool_id=response.tool_calls[0]['id']
    
#     result=await tools_dict[selected_tool].ainvoke(selected_tool_args)
#     tool_message=ToolMessage(content=result,tool_call_id=tool_id)
#     final_response=await llm_with_tools.ainvoke([prompt,response,tool_message])
#     print(final_response)
# if __name__ == "__main__":
#     asyncio.run(main()) #main function runs asynchronously

import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_ollama import ChatOllama
from langchain_core.messages import ToolMessage

SERVERS={
    "arith":{
        "transport":"stdio",
        "command":"uv",
        "args":[
            "run",
            "fastmcp",
            "run",
            "C:\\Users\\Prathamesh\\prathamesh\\LangGraph_mcp\\fast-mcp-demo-server\\main.py"
        ]
    }
}

async def main():
    
    client= MultiServerMCPClient(SERVERS)
    tools_dict={}
    tools = await client.get_tools()
    for tool in tools:
        tools_dict[tool.name]= tool
    
    model = ChatOllama(model="llama3.1")
    llm_with_tools = model.bind_tools(tools)
    
    prompt = "tell me what is 3+3?"
    
    ai_response= await llm_with_tools.ainvoke(prompt)
    print("ai repsponse is",ai_response)
    
    tool_name = ai_response.tool_calls[0]['name']
    tool_id = ai_response.tool_calls[0]['id']
    tool_args = ai_response.tool_calls[0]['args']
    
    tool_response = await tools_dict[tool_name].ainvoke(tool_args)
    print("tool_response is",tool_response)
    
    tool_msg = ToolMessage(content= tool_response, tool_call_id=tool_id)
    print("tool message is",tool_msg)
    
    final_result = await llm_with_tools.ainvoke([prompt, ai_response, tool_msg])
    print("final result is",final_result)
    
if __name__ == "__main__":
    asyncio.run(main())