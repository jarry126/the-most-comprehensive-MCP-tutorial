from ast import main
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

def read_document(table: str) -> str:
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


# 主程序入口
if __name__ == "__main__":
    # 初始化并运行 FastMCP 服务器，使用标准输入输出作为传输方式
    read_document("students_info")
    
