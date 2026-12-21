from langchain_community.tools import DuckDuckGoSearchRun
from fastmcp import FastMCP
import requests 

mcp=FastMCP("multi_work")

@mcp.tool()
async def calculator(a:float, b:float,operation:str)->dict:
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
        return {}
        print("error in executing the calculator tool",e)
        
@mcp.tool()
async def conversion_factor(base_currency:str, target_currency:str) ->float:
    "this function return the conversion factor between the provided base currency and target currency"
    url= f"https://v6.exchangerate-api.com/v6/263dc04f225d2412caa6c2e3/pair/{base_currency}/{target_currency}"
    response= requests.get(url)
    return response.json()["conversion_rate"]    

if __name__== "__main__":
    mcp.run()