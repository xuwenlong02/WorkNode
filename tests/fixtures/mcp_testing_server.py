"""Actual MCP fixture: explicit local test data and inert operations only."""
import argparse
import asyncio
import os
from pydantic import BaseModel
from mcp.server.fastmcp import FastMCP

parser = argparse.ArgumentParser()
parser.add_argument('--transport',default='stdio')
parser.add_argument('--port',type=int,default=8199)
args = parser.parse_args()
server = FastMCP('WorkNode MCP QA',host='127.0.0.1',port=args.port,log_level='ERROR')


@server.tool()
async def echo(message:str='hello')->dict[str,str|bool]:
    return {'message':message,'fixture':True}


class SumResult(BaseModel):
    sum:int


@server.tool()
def add(a:int,b:int)->SumResult:
    return SumResult(sum=a+b)


@server.tool()
def failure()->str:
    raise ValueError('intentional fixture error')


@server.tool()
async def wait(seconds:float=10)->dict:
    await asyncio.sleep(seconds)
    return {'waited':seconds}


@server.tool()
def context()->dict[str,str]:
    return {'cwd':os.getcwd(),'env':os.environ.get('WORKNODE_MCP_QA','')}


@server.resource('fixture://status')
def status()->str:
    return 'fixture resource ready'


@server.resource('fixture://item/{name}')
def item(name:str)->str:
    return 'fixture item '+name


@server.prompt()
def greeting(name:str)->str:
    return 'Hello '+name


if __name__=='__main__':
    server.run(transport=args.transport)
