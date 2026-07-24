"""
第7步：对话记忆 (Sessions)

学习如何使用 Sessions 让 Agent 记住对话历史。
这对于构建连续对话的聊天机器人非常重要。

运行方式：
    python session_demo.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # 导入 DeepSeek 配置

from agents import Agent, Runner, SQLiteSession



def demo_basic_session():
    """演示基本的 Session 使用"""
    print("\n【演示1】基本 Session 使用")
    print("-" * 30)
    
    agent = Agent(
        name="记忆助手",
        instructions="你是友好的助手，记住用户告诉你的信息。",
        model="deepseek-v4-flash",
    )
    
    # 创建 Session（db_path="file.db" 持久化到文件；不传则默认内存模式，重启丢失）
    session = SQLiteSession("demo_user_001", db_path="demo_chats.db")
    
    # 第一轮对话
    print("\n[User] 用户: 我叫小明，住在杭州")
    result = Runner.run_sync(agent, "我叫小明，住在杭州", session=session)
    print(f"[AI] 助手: {result.final_output}")
    
    # 第二轮对话（Agent 应该记得之前的信息）
    print("\n[User] 用户: 我叫什么名字？住在哪里？")
    result = Runner.run_sync(agent, "我叫什么名字？住在哪里？", session=session)
    print(f"[AI] 助手: {result.final_output}")
    
    # 第三轮对话
    print("\n[User] 用户: 我喜欢蓝色")
    result = Runner.run_sync(agent, "我喜欢蓝色", session=session)
    print(f"[AI] 助手: {result.final_output}")
    
    # 验证记忆
    print("\n[User] 用户: 我喜欢的颜色是什么？")
    result = Runner.run_sync(agent, "我喜欢的颜色是什么？", session=session)
    print(f"[AI] 助手: {result.final_output}")


def demo_multiple_users():
    """演示多个用户各自独立的 Session"""
    print("\n\n【演示2】多个用户各自独立的记忆")
    print("-" * 30)
    
    agent = Agent(
        name="客服",
        instructions="你是客服，记住每个用户的信息。",
        model="deepseek-v4-flash",
    )
    
    # 用户A的 Session
    session_a = SQLiteSession("user_A")
    
    print("\n--- 用户A ---")
    print("[User]A: 我是张三，订单号是12345")
    result = Runner.run_sync(agent, "我是张三，订单号是12345", session=session_a)
    print(f"[AI]: {result.final_output}")
    
    # 用户B的 Session
    session_b = SQLiteSession("user_B")
    
    print("\n--- 用户B ---")
    print("[User]B: 我是李四，订单号是67890")
    result = Runner.run_sync(agent, "我是李四，订单号是67890", session=session_b)
    print(f"[AI]: {result.final_output}")
    
    # 验证各自记忆
    print("\n--- 验证记忆 ---")
    print("[User]A: 我的订单号是多少？")
    result = Runner.run_sync(agent, "我的订单号是多少？", session=session_a)
    print(f"[AI] (对用户A): {result.final_output}")
    
    print("\n[User]B: 我的订单号是多少？")
    result = Runner.run_sync(agent, "我的订单号是多少？", session=session_b)
    print(f"[AI] (对用户B): {result.final_output}")


def demo_session_persistence():
    """演示 Session 的持久化"""
    print("\n\n【演示3】Session 持久化")
    print("-" * 30)
    
    agent = Agent(
        name="助手",
        instructions="记住用户信息。",
        model="deepseek-v4-flash",
    )
    
    session_name = "persistent_user"
    
    # 第一次运行：保存信息到文件
    print("\n第一次运行：保存信息")
    session1 = SQLiteSession(session_name, db_path="persistent.db")
    result = Runner.run_sync(agent, "我的生日是1990年5月20日", session=session1)
    print(f"[AI]: {result.final_output}")
    
    # 第二次运行：创建新的 Session 对象，用相同的 db_path 和 session_id
    print("\n第二次运行：使用相同的 Session 名字和数据库文件")
    session2 = SQLiteSession(session_name, db_path="persistent.db")
    result = Runner.run_sync(agent, "我的生日是哪天？", session=session2)
    print(f"[AI]: {result.final_output}")
    
    print("\n[Tip] 注意：即使创建了新的 Session 对象，")
    print("   只要 session_id 和 db_path 相同，就能读取之前的对话。")
    print("   数据保存在 SQLite 数据库文件中。")
    print("   db_path 不传则默认内存模式，进程结束数据就丢了。")


def main():
    print("\n>> Sessions - 对话记忆")
    print("=" * 50)
    
    demo_basic_session()
    demo_multiple_users()
    demo_session_persistence()
    
    print("\n\n" + "=" * 50)
    print("[OK] Sessions 学习完成！")
    print("""
[Tip] 要点：
   - SQLiteSession(name) 默认内存模式，重启丢失
   - SQLiteSession(name, db_path="file.db") 持久化到文件
   - 相同 name + db_path 的 Session 共享对话历史
   - 用 SessionSettings(limit=N) 限制发给 LLM 的历史条数，控制 token 消耗
    
[Tip] 对比不同方式：
   | 方式 | 存储 | 持久化 | 场景 |
   |------|------|--------|------|
   | to_input_list() | 内存 | ❌ | 简单场景 |
   | SQLiteSession(name) | 内存 | ❌ | 测试/临时 |
   | SQLiteSession(name, db_path="x.db") | 文件 | ✅ | 单机应用 |
   | RedisSession(name) | Redis | ✅ | 分布式应用 |
""")
    
    '''
    # 清理测试数据库
    import os
    for db_file in ["demo_chats.db", "persistent.db"]:
        if os.path.exists(db_file):
            os.remove(db_file)
    print("（已清理测试数据库文件）")
    
    print("\n下一步：完整实战示例")
    print("   python 09_complete_example/customer_service.py")
    '''


if __name__ == "__main__":
    main()
