"""
Session 数据库管理工具

用于查看和清理 SQLiteSession 存储的对话数据。

用法：
    python 08_session/session_manager.py --db demo_chats.db                    # 查看所有会话
    python 08_session/session_manager.py --db demo_chats.db -s demo_user_001        # 查看指定用户
    python 08_session/session_manager.py --db chats.db --clean 7 --dry-run  # 试运行清理
    python 08_session/session_manager.py --db chats.db --clean 7          # 清理 7 天前数据
    python 08_session/session_manager.py --db /path/to/other.db           # 指定任意数据库

参数：
    --db      数据库文件路径（默认: chats.db）
    -s        查看指定 session_id 的消息
    --limit   显示消息条数（默认 10）
    --clean   清理 N 天前的数据（0 = 全部）
    --dry-run 试运行，不实际删除，配合 --clean 使用
"""

import os
import sys
import sqlite3
import argparse
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ==================== 配置 ====================
DB_PATH = "chats.db"  # 默认数据库文件路径，可按需修改


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    if not os.path.exists(db_path):
        print(f"[!] 数据库文件不存在: {db_path}")
        print(f"    请先运行 session_demo.py 生成数据，或指定正确的路径")
        sys.exit(1)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # 让查询结果可以用列名访问
    return conn


# ==================== 查看功能 ====================

def show_overview(conn: sqlite3.Connection):
    """显示所有会话的概览"""
    print("\n" + "=" * 60)
    print("📊 会话概览")
    print("=" * 60)

    rows = conn.execute("""
        SELECT s.session_id,
               s.created_at,
               s.updated_at,
               COUNT(m.id) AS message_count
        FROM agent_sessions s
        LEFT JOIN agent_messages m ON s.session_id = m.session_id
        GROUP BY s.session_id
        ORDER BY s.updated_at DESC
    """).fetchall()

    if not rows:
        print("  (无会话数据)")
        return

    for r in rows:
        print(f"\n  会话: {r['session_id']}")
        print(f"    创建时间: {r['created_at']}")
        print(f"    最后活跃: {r['updated_at']}")
        print(f"    消息数量: {r['message_count']} 条")


def show_messages(conn: sqlite3.Connection, session_id: str, limit: int = 10):
    """显示指定会话的最近 N 条消息"""
    rows = conn.execute("""
        SELECT message_data, created_at
        FROM agent_messages
        WHERE session_id = ?
        ORDER BY created_at DESC
        LIMIT ?
    """, (session_id, limit)).fetchall()

    if not rows:
        print(f"  会话 {session_id} 无消息")
        return

    print(f"\n  最近 {len(rows)} 条消息（从新到旧）:")
    for r in reversed(rows):
        print(f"    [{r['created_at']}] {r['message_data'][:100]}...")


def show_stats(conn: sqlite3.Connection):
    """显示数据库统计信息"""
    print("\n" + "=" * 60)
    print("📈 数据库统计")
    print("=" * 60)

    total_sessions = conn.execute("SELECT COUNT(*) FROM agent_sessions").fetchone()[0]
    total_messages = conn.execute("SELECT COUNT(*) FROM agent_messages").fetchone()[0]

    earliest = conn.execute(
        "SELECT MIN(created_at) FROM agent_messages"
    ).fetchone()[0] or "N/A"
    latest = conn.execute(
        "SELECT MAX(created_at) FROM agent_messages"
    ).fetchone()[0] or "N/A"

    print(f"  会话总数: {total_sessions}")
    print(f"  消息总数: {total_messages}")
    print(f"  最早消息: {earliest}")
    print(f"  最新消息: {latest}")


# ==================== 清理功能 ====================

def clean_old_messages(conn: sqlite3.Connection, days: int, dry_run: bool = False):
    """清理 N 天前的消息，同时清理对应的空会话"""
    print(f"\n" + "=" * 60)
    print(f"🧹 清理 {days} 天前的数据" + (" (试运行，不会实际删除)" if dry_run else ""))
    print("=" * 60)

    # 统计将要删除的消息
    count = conn.execute("""
        SELECT COUNT(*) FROM agent_messages
        WHERE created_at < datetime('now', ? || ' days')
    """, (f"-{days}",)).fetchone()[0]

    print(f"  {days} 天前的消息: {count} 条")

    if count == 0:
        print(f"  无需清理")
        return

    if dry_run:
        print(f"  (试运行模式，未实际删除)")
        return

    # 执行删除
    conn.execute("""
        DELETE FROM agent_messages
        WHERE created_at < datetime('now', ? || ' days')
    """, (f"-{days}",))

    # 外键 CASCADE 会自动删对应 sessions，但如果 messages 表用了 CASCADE，
    # 这里清理空会话
    conn.execute("""
        DELETE FROM agent_sessions
        WHERE session_id NOT IN (
            SELECT DISTINCT session_id FROM agent_messages
        )
    """)

    conn.commit()
    print(f"  已删除 {count} 条 {days} 天前的消息")
    print(f"  已清理无消息的空会话")


# ==================== 入口 ====================

def main():
    parser = argparse.ArgumentParser(description="SQLiteSession 数据库管理工具")
    parser.add_argument("--db", default=DB_PATH, help=f"数据库文件路径（默认: {DB_PATH}）")
    parser.add_argument("--clean", type=int, metavar="DAYS",
                        help="清理 N 天前的数据")
    parser.add_argument("--dry-run", action="store_true",
                        help="试运行模式，只显示将删除多少条，不实际删除")
    parser.add_argument("--session", "-s", help="查看指定会话的消息")
    parser.add_argument("--limit", type=int, default=10,
                        help="查看消息的条数（默认 10）")
    args = parser.parse_args()

    conn = get_connection(args.db)

    if args.clean is not None:
        clean_old_messages(conn, args.clean, dry_run=args.dry_run)
    elif args.session:
        show_messages(conn, args.session, args.limit)
    else:
        show_overview(conn)
        show_stats(conn)

    conn.close()


if __name__ == "__main__":
    main()
