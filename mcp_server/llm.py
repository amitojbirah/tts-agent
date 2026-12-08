from openai import OpenAI
import asyncio
from mcp import Client, StdioServerParameters, stdio_client
import json

client = OpenAI(base_url="http://localhost:11434/v1", api_key="fake-key")


response = client.chat.completions.create(
    model="qwen2.5:7b",                                    
    messages=[{"role": "user", "content": "What is the capital of France?"}],  
)


print(response.choices[0].message.content)


params = StdioServerParameters(command="python", args=["mcp_server/toy-server.py"])

async def main():
    async with Client(stdio_client(params)) as mcp_client:
        result = await mcp_client.list_tools()

        openai_tools=[]
        for x in result.tools:
            openai_tools.append({
                "type":"function",
                "function":{
                "name": x.name,
                "description": x.description,
                "parameters": x.input_schema,
                },
            })
        messages = [
            {"role": "system", "content": (
                "You answer questions about Windsor 311 service requests using the tools. "
                "Always call get_schema first. To filter by ward, use column='Ward' and value like 'WARD 4'. "
                "If a tool returns 0 rows, check your value and try again before answering. "
                "If a tool returns an error, fix your arguments and call the tool again. Do not ask the user. "
                "Only use numbers from tool results. If you don't know, say so. Never make up answers."
            )},
            {"role": "user", "content": "How many service requests are in Ward 4?"},
        ]    

        for round_num in range(5):  
            print(f"Round {round_num + 1}:")

            response = client.chat.completions.create(
                model="qwen2.5:7b",                                    
                messages= messages,
                tools=openai_tools,
            )

            message = response.choices[0].message
            # call = message.tool_calls[0]
            # name=call.function.name
            # args=json.loads(call.function.arguments)
            # tool_result = await mcp_client.call_tool(name, args)
            # print(tool_result)

            messages.append(message)

            if not message.tool_calls:
                print("No tool calls in the message. Ending the loop.",message.content)
                break
            for call in message.tool_calls:
                name = call.function.name
                args = json.loads(call.function.arguments)
                tool_result = await mcp_client.call_tool(name, args)
                print(f"Tool result for {name}: {tool_result.content[0].text}")
                messages.append({
                    "role": "tool",                
                    "tool_call_id": call.id,          
                    "content": tool_result.content[0].text,               
                })
        else:
            print("Stopped: hit 5 rounds without a final answer")

        
        # final = client.chat.completions.create(
        #     model="qwen2.5:7b",
        #     messages=messages,
        #     tools=openai_tools,
        # )
        # print(final.choices[0].message.content)


asyncio.run(main())