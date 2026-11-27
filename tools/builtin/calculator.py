"""内置计算工具"""
import ast
import operator
from typing import Any, Dict, List

from ..base import Tool, ToolParameter

# 只允许这些运算符，杜绝 eval 执行任意代码
_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval_node(node: ast.AST) -> float:
    """递归求值，只放行数字和四则运算"""
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](_eval_node(node.operand))
    raise ValueError(f"不支持的表达式片段: {ast.dump(node)}")


class CalculatorTool(Tool):
    """计算工具：安全地做四则运算"""

    def __init__(self):
        super().__init__(
            name="calculator",
            description="执行数学计算，支持 + - * / // % ** 和括号",
        )

    def run(self, parameters: Dict[str, Any]) -> str:
        expression = parameters.get("expression")
        if not expression:
            return "错误：缺少 expression 参数"
        try:
            result = _eval_node(ast.parse(expression, mode="eval"))
        except Exception as e:
            return f"计算失败: {e}"
        return str(result)

    def get_parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="expression",
                type="string",
                description="要计算的数学表达式，例如 2 + 3 * 4",
                required=True,
            )
        ]
