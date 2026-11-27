"""异步工具执行器：让互不依赖的工具并行执行"""
import asyncio
import concurrent.futures
from typing import Any, Dict, List

from .registry import ToolRegistry


class AsyncToolExecutor:
    """异步工具执行器"""

    def __init__(self, registry: ToolRegistry, max_workers: int = 4):
        self.registry = registry
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)

    async def execute_tool_async(self, tool_name: str, input_data: Any) -> str:
        """异步执行单个工具"""
        # 必须取「正在运行」的事件循环；get_event_loop() 在新版本已废弃
        loop = asyncio.get_running_loop()

        def _execute():
            return self.registry.execute_tool(tool_name, input_data)

        # 把同步的工具调用丢进线程池，await 期间不阻塞事件循环
        return await loop.run_in_executor(self.executor, _execute)

    async def execute_tools_parallel(self, tasks: List[Dict[str, Any]]) -> List[str]:
        """并行执行多个工具"""
        print(f"🚀 开始并行执行 {len(tasks)} 个工具任务")

        async_tasks = [
            self.execute_tool_async(task["tool_name"], task["input_data"])
            for task in tasks
        ]

        # gather 同时等待全部任务，返回值顺序与传入顺序一致
        results = await asyncio.gather(*async_tasks)

        print("✅ 所有工具任务执行完成")
        return list(results)

    def shutdown(self):
        """显式释放线程池"""
        self.executor.shutdown(wait=True)

    def __del__(self):
        """对象销毁时兜底清理"""
        if hasattr(self, "executor"):
            self.executor.shutdown(wait=False)
