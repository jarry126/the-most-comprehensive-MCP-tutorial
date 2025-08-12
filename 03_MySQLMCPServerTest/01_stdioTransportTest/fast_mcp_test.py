import os
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.server import MCPResource
import logging
from mcp.types import TextContent
import pymysql
from dotenv import load_dotenv
from mcp.server.fastmcp.resources import FunctionResource

# 日志相关配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("fast_mcp_test")



# 获取数据库配置
def get_db_config():
    # 加载 .env 文件中的环境变量到系统环境变量中
    load_dotenv(dotenv_path="/Users/liushanshan/juke-ai/2025年聚客第五期/L1/13-LangGraph_MCP/资料/第10章_MCP应用技术开发/chapter10-mcp/03_MySQLMCPServerTest/01_stdioTransportTest/.env")
    # 从环境变量中获取数据库配置
    config = {
        "host": os.getenv("MYSQL_HOST"),
        "user": os.getenv("MYSQL_USER"),
        "password": os.getenv("MYSQL_PASSWORD"),
        "database": os.getenv("MYSQL_DATABASE")
    }

    # 检查是否存在配置中的关键字段
    # 记录错误信息，提示用户检查环境变量
    if not all([config["user"], config["password"], config["database"]]):
        logger.error("Missing required database configuration. Please check environment variables:")
        logger.error("MYSQL_USER, MYSQL_PASSWORD, and MYSQL_DATABASE are required")
        # 抛出一个 ValueError 异常，终止函数的执行
        raise ValueError("Missing required database configuration")

    # 配置完整，则返回包含数据库配置的字典config
    return config


mcp = FastMCP(name="Resource Example")



@mcp.tool()
async def mysql_tool(sql_execute: str) -> list[TextContent]:
# async def mysql_tool(sql_execute: str) -> str:
    
    """Execute an SQL query on the MySQL server

    Args:
        sql_execute (str): The SQL query to execute

    Returns:
        list[TextContent]: response
    """
    try:
        # 获取数据库配置
        config = get_db_config()
        with pymysql.connect(**config) as conn:
            # 创建一个数据库游标 cursor，用于执行 SQL 查询
            # with 确保游标在操作完成后自动关闭
            with conn.cursor() as cursor:
                # 执行 SQL 查询，参数为用户提供的 query
                cursor.execute(sql_execute)

                # 检查查询是否以 "SHOW TABLES" 开头（忽略大小写和前后空格）
                # 这是对特定 SQL 命令的特殊处理
                if sql_execute.strip().upper().startswith("SHOW TABLES"):
                    # 使用 fetchall() 获取所有结果，返回的每个结果是一个元组（包含表名）
                    tables = cursor.fetchall()
                    # 第一行为表头
                    result = ["Tables_in_" + config["database"]]
                    # 其余行为表名
                    result.extend([table[0] for table in tables])
                    # 返回一个包含表名的 TextContent 对象列表，文本以换行符分隔
                    return [TextContent(type="text", text="\n".join(result))]
                
                # 检查查询是否以 "SELECT" 开头，表明这是一个读取数据的查询
                elif sql_execute.strip().upper().startswith("SELECT"):
                    # 获取列名 cursor.description 返回列的描述信息 列表推导式提取列名
                    columns = [desc[0] for desc in cursor.description]
                    # 获取行数据 使用 fetchall() 获取所有结果 列表推导式将每行数据转换为逗号分隔的字符串
                    rows = cursor.fetchall()
                    # 构建结果字符串 第一行是列名，后续是数据行 用换行符拼接各行，形成完整的 CSV 格式
                    result = [",".join(map(str, row)) for row in rows]
                    # 返回一个包含查询结果的 TextContent 对象
                    return [TextContent(type="text", text="\n".join([",".join(columns)] + result))]
                    # return "\n".join([",".join(columns)] + result)
                
                
                # 对于非 "SHOW TABLES" 和非 "SELECT" 的查询（如 INSERT, UPDATE, DELETE 等）
                else:
                    # 提交事务以确保更改生效
                    conn.commit()
                    # 返回成功消息，包含受影响的行数 cursor.rowcount
                    return [TextContent(type="text", text=f"Query executed successfully. Rows affected: {cursor.rowcount}")]
                    # return f"Query executed successfully. Rows affected: {cursor.rowcount}"
    # 捕获数据库操作期间发生的任何异常
    except Exception as e:
        logger.error(f"Error executing SQL '{sql_execute}': {e}")
        return [TextContent(type="text", text=f"Error executing query: {str(e)}")]

"获取表内容"
def get_column_comments(table: str) -> list:
    config = get_db_config()
    try:
        with pymysql.connect(**config) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT COLUMN_NAME, COLUMN_TYPE, COLUMN_COMMENT
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = '{config['database']}' AND TABLE_NAME = '{table}'
                    """
                )
                return cursor.fetchall()
    except Exception as e:
        logger.error(f"Error fetching column comments: {str(e)}")
        return []



@mcp.resource("mysql://{table}/data")
async def read_document(table: str) -> str:
    print(f"data为：{table}")
    # 获取数据库配置
    config = get_db_config()

    try:
        # 使用数据库连接库的 connect 方法，使用 config 中的配置参数连接到数据库
        # with 确保在连接关闭时资源被正确释放
        with pymysql.connect(**config) as conn:
            # 创建一个数据库游标 cursor，用于执行 SQL 查询
            # with 确保游标在操作完成后自动关闭
            with conn.cursor() as cursor:
                # 获取表描述
                table_src = get_column_comments(table=table)
                """
                        (('id', 'int unsigned', ''), 
                        ('StuAge', 'varchar(255)', '年龄'), 
                        ('StuName', 'varchar(255)', '姓名'), 
                        ('StuNum', 'varchar(255)', '编号'))
                """
                print(f"表描述为：{table_src}")
                
                # 格式化表结构说明
                table_desc_lines = [
                    f"{col[0]},{col[1]},{col[2] if col[2] else ''}" for col in table_src
                ]
                table_desc_str = "字段名,类型,注释\n" + "\n".join(table_desc_lines)
                
                # 执行 SQL 查询，读取表中的前 100 条记录
                # 注意：此处直接使用 table 变量拼接查询字符串，有潜在的 SQL 注入风险
                cursor.execute(f"SELECT * FROM {table} LIMIT 100")
                # 获取表的列名：
                # cursor.description 返回查询结果的列描述信息
                # 列表推导式提取每列的名称（desc[0]）
                columns = [desc[0] for desc in cursor.description]
                # 使用 fetchall 方法获取查询结果的所有行
                # 返回值 rows 是一个包含多行数据的列表，每行是一个元组
                rows = cursor.fetchall()
                # 使用列表推导式将每行数据转换为逗号分隔的字符串
                # map(str, row) 将行中的每个元素转换为字符串
                # ",".join(...) 将字符串连接成一行数据
                # 结果存储在 result 列表中
                result = [",".join(map(str, row)) for row in rows]
                # # 将列名（作为第一行）和数据行组合成最终字符串返回
                # sql_execute_response = "\n".join([",".join(columns)] + result)
                # print(f"执行sql工具最终结果：{sql_execute_response}")
                # return sql_execute_response
                # 将列名（作为第一行）和数据行组合成最终字符串返回
                sql_execute_response = "\n".join([",".join(columns)] + result)
                # 拼接表结构说明和原有数据，中间用空行隔开
                final_response = (
                    "# 表结构\n"
                    f"{table_desc_str}\n\n"
                    "# 表数据\n"
                    f"{sql_execute_response}"
                )
                print(f"执行sql工具最终结果：{final_response}")
                return final_response
    # 捕获数据库连接或查询期间发生的任何异常
    except Exception as e:
        logger.error(f"Database error reading resource {table}: {str(e)}")
        raise RuntimeError(f"Database error: {str(e)}")


@mcp.resource("config://settings")
async def get_settings() -> str:
    """Get application settings."""
    return """{
  "theme": "dark",
  "language": "en",
  "debug": false
}"""

# 覆盖_resource_manager的list_resources方法
def custom_resource_manager_list_resources():
    """Custom list_resources for resource manager."""
    logger.info("Listing all resources dynamically...")
    # 获取数据库配置
    config = get_db_config()
    # 模拟动态获取资源列表（类似于数据库查询）
    # 在实际应用中，这里可能是数据库查询、文件系统扫描等
    
    resources = []
    

    # 连接数据库
    # with 语句用于确保连接在使用完成后自动关闭（即使发生异常）
    with pymysql.connect(**config) as conn:
        # 创建一个数据库游标 cursor，用于执行 SQL 查询
        # with 确保游标在操作完成后自动关闭
        with conn.cursor() as cursor:
            # 执行 SQL 查询 SHOW TABLES，它列出当前数据库中的所有表
            cursor.execute("SHOW TABLES")
            # 使用 fetchall 方法获取查询结果，返回一个包含所有表名的列表
            tables = cursor.fetchall()
            logger.info(f"Found tables: {tables}")
        
            # 初始化一个空列表 resources，用于存储 Resource 对象
            resources = []
            # 遍历 tables 列表，每次迭代处理一个表名
            for table in tables:
                # 创建一个 Resource 对象
                # 填充其属性：
                # uri: 表的唯一资源标识符
                # name: 资源的名称
                # mimeType: MIME 类型，表示资源的数据类型
                # description: 描述信息
                resources.append(
                        FunctionResource(
                        uri=f"mysql://{table[0]}/data",
                        name=f"Table: {table[0]}",
                        mimeType="text/plain",
                        description=f"Data in table: {table[0]}",
                        fn=read_document
                    )
                )

    
    
    resources.append(
        FunctionResource(
            uri="config://settings",
            name="config://settings",
            description="Application settings configuration",
            mime_type="text/plain",
            fn=get_settings
        )
    )
    
    # # 动态创建资源（类似于Server的实现方式）
    # for item in dynamic_resources:
    #     resources.append(
    #         FunctionResource(
    #             uri=f"file://documents/{item['name']}",
    #             name=f"Document: {item['name']}",
    #             description=f"{item['type'].title()} file: {item['name']}",
    #             mime_type="text/plain",
    #             fn=lambda name=item['name']: read_document(name)
    #         )
    #     )

    logger.info(f"Returning {len(resources)} resources dynamically")
    return resources

# 覆盖_resource_manager的list_resources方法 TODO 使用此方法，才能跟Server中获取资源列表对齐。
mcp._resource_manager.list_resources = custom_resource_manager_list_resources
    
# 主程序入口
if __name__ == "__main__":
    # 初始化并运行 FastMCP 服务器，使用标准输入输出作为传输方式    
    mcp.run(transport='stdio')