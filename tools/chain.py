"""工具链：把多个工具按步骤串起来，支持结果变量传递"""
from typing import Any, Dict, List, Optional

from .registry import ToolRegistry


class ToolChain:
    """工具链 - 支持多个工具的顺序执行"""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.steps: List[Dict[str, Any]] = []

    def add_step(self, tool_name: str, input_template: str, output_key: Optional[str] = None):
        """
        添加工具执行步骤

        Args:
            tool_name: 工具名称
            input_template: 输入模板，支持 {变量} 替换
            output_key: 输出结果的键名，供后续步骤引用
        """
        self.steps.append({
            "tool_name": tool_name,
            "input_template": input_template,
            "output_key": output_key or f"step_{len(self.steps)}_result",
        })
        return self

    def execute(self, registry: ToolRegistry, initial_input: str,
                context: Optional[Dict[str, Any]] = None) -> str:
        """执行工具链"""
        if not self.steps:
            return "❌ 工具链为空，请先调用 add_step()"

        # 复制一份，避免修改调用方传入的字典
        context = dict(context or {})
        context["input"] = initial_input

        print(f"🔗 开始执行工具链: {self.name}")

        for i, step in enumerate(self.steps, 1):
            tool_name = step["tool_name"]
            input_template = step["input_template"]
            output_key = step["output_key"]

            # 替换模板中的变量
            try:
                tool_input = input_template.format(**context)
            except KeyError as e:
                return f"❌ 工具链执行失败:模板变量 {e} 未找到"

            print(f"  步骤 {i}: 使用 {tool_name} 处理 '{tool_input[:50]}...'")

            # 执行工具
            result = registry.execute_tool(tool_name, tool_input)
            context[output_key] = result

            print(f"  ✅ 步骤 {i} 完成，结果长度: {len(result)} 字符")

        final_result = context[self.steps[-1]["output_key"]]
        print(f"🎉 工具链 '{self.name}' 执行完成")
        return final_result

    def __str__(self) -> str:
        return f"ToolChain(name={self.name}, steps={[s['tool_name'] for s in self.steps]})"


class ToolChainManager:
    """工具链管理器"""

    def __init__(self, registry: ToolRegistry):
        self.registry = registry
        self.chains: Dict[str, ToolChain] = {}

    def register_chain(self, chain: ToolChain):
        """注册工具链"""
        self.chains[chain.name] = chain
        print(f"✅ 工具链 '{chain.name}' 已注册")

    def execute_chain(self, chain_name: str, input_data: str,
                      context: Optional[Dict[str, Any]] = None) -> str:
        """执行指定的工具链"""
        if chain_name not in self.chains:
            return f"❌ 工具链 '{chain_name}' 不存在"

        return self.chains[chain_name].execute(self.registry, input_data, context)

    def list_chains(self) -> List[str]:
        """列出所有工具链"""
        return list(self.chains.keys())


def create_research_chain() -> ToolChain:
    """创建一个研究工具链：搜索 -> 计算"""
    chain = ToolChain(
        name="research_and_calculate",
        description="搜索信息并进行相关计算",
    )

    # 步骤1：搜索信息
    chain.add_step(
        tool_name="search",
        input_template="{input}",
        output_key="search_result",
    )

    # 步骤2：基于上一步结果计算（模板必须是合法的数学表达式）
    chain.add_step(
        tool_name="calculator",
        input_template="{search_result}",
        output_key="calculation_result",
    )

    return chain
