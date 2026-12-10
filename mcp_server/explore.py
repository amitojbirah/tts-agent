import asyncio
from mcp import Client, StdioServerParameters, stdio_client
 


# params= StdioServerParameters(command='python', args=['mcp_server/toy-server.py'])
params= StdioServerParameters(command="npx",
    args=["-y", "@modelcontextprotocol/server-filesystem", "D:/tts-agent/sandbox"],)
async def main():
    async with Client(stdio_client(params)) as mcp_client:
        # resources = await mcp_client.list_resources()
        # print(resources)

        # about = await mcp_client.read_resource("windsor://about")
        # print("ABOUT:", about)

       
        # ward = await mcp_client.read_resource("windsor://ward/4")
        # print("WARD:", ward)

        # # ---- PROMPTS ----
        # prompts = await mcp_client.list_prompts()
        # print("PROMPTS:", prompts)

       
        # prompt = await mcp_client.get_prompt("analyze_ward", {"ward": "4"})
        # print("PROMPT:", prompt)

        tools = await mcp_client.list_tools()
        for t in tools.tools:
            # TODO: print each tool's name AND its annotations
            #   hint: you saw both fields when you printed a whole tool on Step 3a
            print(t.name, t.annotations)

asyncio.run(main())

