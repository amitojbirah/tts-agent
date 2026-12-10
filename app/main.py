from fastapi import FastAPI
import pandas as pd
from pathlib import Path
from pydantic import BaseModel
from mcp_server.llm import run_agent

app = FastAPI()

csv_path=Path(__file__).resolve().parent.parent / "toy-data.csv"
df=pd.read_csv(csv_path)


@app.get("/health")
def health():
    return {"status":"ok"}

@app.get("/ward/{ward}")
def ward_count(ward:str):
    ward= "WARD "+ ward
    df_ward=df["Ward"]==ward
    a= len(df[df_ward])
    return {"ward":ward , "count":a }

# Shape of the JSON coming IN
class AskRequest(BaseModel):
    que:str
    

# Shape of the JSON going OUT
class AskResponse(BaseModel):
    ans:str
    


@app.post("/ask")
async def ask(req: AskRequest) -> AskResponse:
    answer=await run_agent(req.que)
    return AskResponse(ans=answer)