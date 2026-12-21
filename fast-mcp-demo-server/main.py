from __future__ import annotations
import random 
from fastmcp import FastMCP

# # create  a FastMCP server  instance
# mcp = FastMCP(name="Demo Server")

# @mcp.tool
# def roll_dice(n_dice: int=1) -> list[int]:
#     "roll n_dice 6-sided dice and return the results"
#     return [random.randint(1,6) for _ in range(n_dice)]

# @mcp.tool
# def add_numbers(a:float, b:float) -> float:
#     "add two numbers"
#     return a+b

# if __name__ == "__main__":
#     mcp.run()

# mcp=FastMCP("arith")

# def _as_number(x):
#     if isinstance(x,(int,float)):
#         return float(x)
#     elif isinstance(x,str):
#         return float(x.strip())
#     else:
#         raise TypeError("expected int,float,str")
    
# @mcp.tool()
# async def add(a: float, b: float) -> float:
#     return _as_number(a) + _as_number(b)

# @mcp.tool()
# async def multiply(a: float, b: float) -> float:
#     return _as_number(a) * _as_number(b)

# if __name__=="__main__":
#     mcp.run()



mcp=FastMCP("arith")

@mcp.tool
async def add(a:float, b:float) -> float:
    return a+b

@mcp.tool
async def multiply(a:float,b:float) -> float:
    return a*b 

if __name__=="__main__":
    mcp.run()

# mcp=FastMCP("vector_db")
# from app.utilsl import context_db
# @mcp.tool()
# def retrieve_context(username:str,query:str) -> list[str]:
#     vdb=context_db(username)
#     docs=vdb.similarity_search(query,k=4)
#     return [d.page_content for d in docs]

# @mcp.tool()
# def generate_answer(question:str,context:list[str]) -> str:
#     promt=""
    
#     return llm.invoke