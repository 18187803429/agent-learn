"""工具基类：定义所有工具的统一接口"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List

from pydantic import BaseModel


class ToolParameter(BaseModel):
    """工具参数定义"""
    name: str
    type: str
    description: str
    required: bool = True
    default: Any = None


class Tool(ABC):
    """工具基类"""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    def run(self, parameters: Dict[str, Any]) -> str:
        """执行工具"""
        pass

    @abstractmethod
    def get_parameters(self) -> List[ToolParameter]:
        """获取工具参数定义"""
        pass

    def validate_parameters(self, parameters: Dict[str, Any]) -> bool:
        """校验必需参数是否齐全"""
        required_names = [p.name for p in self.get_parameters() if p.required]
        return all(name in parameters for name in required_names)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典，便于序列化或喂给提示词"""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": [p.model_dump() for p in self.get_parameters()],
        }

    def to_openai_schema(self) -> Dict[str, Any]:
        """转换为 OpenAI function calling 的 schema"""
        properties = {}
        required = []
        for param in self.get_parameters():
            prop = {"type": param.type, "description": param.description}
            if param.default is not None:
                prop["description"] += f" (默认: {param.default})"
            if param.type == "array":
                prop["items"] = {"type": "string"}
            properties[param.name] = prop
            if param.required:
                required.append(param.name)

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            },
        }

    def __str__(self) -> str:
        return f"Tool(name={self.name})"

    def __repr__(self) -> str:
        return self.__str__()
