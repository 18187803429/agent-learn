"""工具注册表：统一管理、查找和执行工具"""
from typing import Any, Callable, Dict, List

from .base import Tool, ToolParameter


class ToolRegistry:
    """工具注册表"""

    def __init__(self):
        # Tool 对象：有完整参数定义，适合复杂工具
        self._tools: Dict[str, Tool] = {}
        # 普通函数：一行代码即可注册，适合临时工具
        self._functions: Dict[str, Dict[str, Any]] = {}

    # ---------- 注册 ----------
    def register_tool(self, tool: Tool):
        """注册 Tool 对象"""
        if tool.name in self._tools or tool.name in self._functions:
            print(f"⚠️ 警告: 工具 '{tool.name}' 已存在，将被覆盖。")
        self._tools[tool.name] = tool
        print(f"✅ 工具 '{tool.name}' 已注册。")

    def register_function(self, name: str, description: str, func: Callable[[str], str]):
        """注册普通函数作为工具（参数为单个字符串）"""
        if name in self._tools or name in self._functions:
            print(f"⚠️ 警告: 工具 '{name}' 已存在，将被覆盖。")
        self._functions[name] = {"description": description, "func": func}
        print(f"✅ 工具 '{name}' 已注册。")

    def unregister(self, name: str):
        """注销工具"""
        self._tools.pop(name, None)
        self._functions.pop(name, None)

    # ---------- 查询 ----------
    def get_tool(self, name: str) -> Tool:
        """获取 Tool 对象，函数型工具不支持获取"""
        if name not in self._tools:
            raise KeyError(f"未找到工具: {name}")
        return self._tools[name]

    def list_tools(self) -> List[str]:
        """列出所有已注册工具名"""
        return list(self._tools) + list(self._functions)

    def get_tools_description(self) -> str:
        """生成给 LLM 看的工具清单文本"""
        lines = [f"- {tool.name}: {tool.description}" for tool in self._tools.values()]
        lines += [f"- {name}: {info['description']}" for name, info in self._functions.items()]
        return "\n".join(lines) if lines else "暂无可用工具"

    # ---------- 执行 ----------
    def execute_tool(self, name: str, parameters: Dict[str, Any] | str | None = None) -> str:
        """按名称执行工具，自动区分 Tool 对象与函数工具。

        parameters 允许直接传字符串，此时会按工具的第一个必需参数名自动包装成字典。
        """
        if isinstance(parameters, str):
            parameters = self._to_parameter_dict(name, parameters)
        parameters = parameters or {}

        if name in self._tools:
            tool = self._tools[name]
            if not tool.validate_parameters(parameters):
                missing = [p.name for p in tool.get_parameters() if p.required and p.name not in parameters]
                raise ValueError(f"工具 '{name}' 缺少必需参数: {missing}")
            return tool.run(parameters)

        if name in self._functions:
            info = self._functions[name]
            # 兼容 input / query / text 三种常见键名
            arg = parameters.get("input") or parameters.get("query") or parameters.get("text") or ""
            return info["func"](arg)

        raise KeyError(f"未注册的工具: {name}")

    def _to_parameter_dict(self, name: str, value: str) -> Dict[str, Any]:
        """把裸字符串包装成工具认识的参数字典"""
        if name in self._tools:
            params = self._tools[name].get_parameters()
            required = [p for p in params if p.required] or params
            if required:
                return {required[0].name: value}
        return {"input": value}

    # ---------- 导出 ----------
    def get_parameters(self) -> List[ToolParameter]:
        """汇总所有 Tool 的参数定义"""
        params: List[ToolParameter] = []
        for tool in self._tools.values():
            params.extend(tool.get_parameters())
        return params

    def to_openai_schema(self) -> List[Dict[str, Any]]:
        """导出全部 Tool 的 OpenAI function calling schema"""
        return [tool.to_openai_schema() for tool in self._tools.values()]


# 全局单例：大多数场景直接用它即可
global_registry = ToolRegistry()
