# ClientSession 表示客户端会话，用于与服务器交互
# StdioServerParameters 定义与服务器的 stdio 连接参数
from mcp import ClientSession, StdioServerParameters
# 提供与服务器的 stdio 连接上下文管理器
from mcp.client.stdio import stdio_client
import asyncio



# 为 stdio 连接创建服务器参数
# server_params = StdioServerParameters(
#     # 服务器执行的命令，这里是 python
#     command="python",
#     # 启动命令的附加参数，这里是运行 mysqlMCPServer.py
#     args=["/Users/liushanshan/juke-ai/2025年聚客第五期/L1/13-LangGraph_MCP/资料/第10章_MCP应用技术开发/chapter10-mcp/03_MySQLMCPServerTest/01_stdioTransportTest/mysqlMCPServer.py"],
#     # 环境变量，默认为 None，表示使用当前环境变量
#     env=None
# )

server_params = StdioServerParameters(
    # 服务器执行的命令，这里是 python
    command="python",
    # 启动命令的附加参数，这里是运行 mysqlMCPServer.py
    args=["/Users/liushanshan/juke-ai/2025年聚客第五期/L1/13-LangGraph_MCP/资料/第10章_MCP应用技术开发/chapter10-mcp/03_MySQLMCPServerTest/01_stdioTransportTest/fast_mcp_test.py"],
    # 环境变量，默认为 None，表示使用当前环境变量
    env=None
)


async def run():
    # 创建与服务器的标准输入/输出连接，并返回 read_stream 和 write_stream 流
    async with stdio_client(server_params) as (read_stream, write_stream):
        # 创建一个客户端会话对象，通过 read_stream 和 write_stream 流与服务器交互
        async with ClientSession(read_stream, write_stream) as session:
            # 向服务器发送初始化请求，确保连接准备就绪
            # 建立初始状态，并让服务器返回其功能和版本信息
            capabilities = await session.initialize()
            print(f"Supported capabilities:{capabilities.capabilities}/n/n")

            # 请求服务器列出所有支持的资源
            resources = await session.list_resources()
            """
                列表resources格式：
                    meta = None 
                    nextCursor = None 
                    resources = 
                        [Resource(uri = AnyUrl('mysql://students_info/data'), name = 'Table: students_info', description = 'Data in table: students_info', mimeType = 'text/plain', size = None, annotations = None),
                            Resource(uri = AnyUrl('mysql://students_score/data'), name = 'Table: students_score', description = 'Data in table: students_score', mimeType = 'text/plain', size = None, annotations = None)
                        ] / n / n
            """
            print(f"Supported resources:{resources}/n/n")

            # 获取某具体资源 即某张表中的内容
            resources = await session.read_resource('mysql://students_info/data')
            # resources = await session.read_resource('file://documents/readme.txt')
            
            """
                具体调用返回resources格式:
                    meta=None 
                    contents=
                        [TextResourceContents(uri=AnyUrl('mysql://students_info/data'), mimeType='text/plain', text='id,StuNum,StuName,StuAge\n1,2022001,张三,14\n2,2022002,李四,13\n3,2022003,王五,12')]
            """
            print(f"read_resource:",resources)
            # with open("output.txt", 'w', encoding='utf-8') as file:
            #     file.write(str(resources))

            # 获取可用的工具列表
            tools = await session.list_tools()
            """ tools格式：
                    meta=None 
                    nextCursor=None 
                    tools=[Tool(name='mysql_tool', description='Execute an SQL query on the MySQL server', inputSchema={'type': 'object', 'properties': {'query': {'type': 'string', 'description': 'The SQL query to execute'}}, 'required': ['query']})]/n/n
            """
            print(f"Supported tools:{tools}/n/n")
            # with open("output.txt", 'w', encoding='utf-8') as file:
            #     file.write(str(tools))

            # 工具功能测试
            # result = await session.call_tool("execute_sql",{"query":"SHOW TABLES"})
            result = await session.call_tool("mysql_tool",{"sql_execute":"SELECT * FROM students_info"})
            """
                调用tool返回数据格式：
                    meta=None 
                    content=[TextContent(type='text', text='id,StuNum,StuName,StuAge\n1,2022001,张三,14\n2,2022002,李四,13\n3,2022003,王五,12', annotations=None)] isError=False
            """
            print(f"Supported result:{result}")


if __name__ == "__main__":
    # 使用 asyncio 启动异步的 run() 函数
    asyncio.run(run())
# TODO 使用Fastapi
