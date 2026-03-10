"""
技能管理器 (Skill Manager)

负责加载、管理和执行 Skills。

Skill 文件结构：
skill-name/
├── SKILL.md (required)
│   ├── YAML frontmatter (name, description required)
│   └── Markdown instructions
└── Bundled Resources (optional)
    ├── scripts/    - 可执行代码
    ├── references/ - 参考文档
    └── assets/     - 资源文件（模板、图标等）
"""

import os
import re
import yaml
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Any


@dataclass
class SkillExample:
    """技能示例（Few-shot）"""
    input: Dict[str, Any]
    output: Dict[str, Any]


@dataclass
class Skill:
    """技能定义"""
    name: str
    description: str
    prompt_template: str
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)
    examples: List[SkillExample] = field(default_factory=list)
    required_tools: List[str] = field(default_factory=list)
    version: str = "1.0.0"
    author: str = ""
    tags: List[str] = field(default_factory=list)
    skill_dir: Optional[Path] = None

    def get_tool_schema(self) -> Dict[str, Any]:
        """
        生成 LLM 可调用的工具 Schema

        Schema 格式遵循 OpenAI function calling 规范
        """
        return {
            "type": "function",
            "function": {
                "name": f"use_skill_{self.name}",
                "description": self.description,
                "parameters": self.input_schema
            }
        }


class SkillManager:
    """
    技能管理器

    功能：
    1. 自动发现并加载 skills 目录下的所有技能
    2. 解析 SKILL.md 文件获取技能定义
    3. 提供技能查询和调用接口
    4. 准备技能提示词
    """

    def __init__(self, skills_dir: str = "skills"):
        """
        初始化技能管理器

        Args:
            skills_dir: 技能目录路径，默认为 "skills"
        """
        self.skills_dir = Path(skills_dir)
        self.skills: Dict[str, Skill] = {}
        self._load_all_skills()

    def _parse_skill_md(self, file_path: Path) -> Optional[Skill]:
        """
        解析 SKILL.md 文件

        文件格式：
        ---
        name: skill_name
        description: 技能描述
        input_schema: {...}
        ...

        ---

        # 提示词模板

        详细说明...
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 解析 YAML frontmatter
            if not content.startswith('---'):
                print(f"[SkillManager] 警告: {file_path} 缺少 YAML frontmatter")
                return None

            # 提取 YAML 部分
            parts = content.split('---', 2)
            if len(parts) < 3:
                print(f"[SkillManager] 警告: {file_path} YAML frontmatter 格式错误")
                return None

            yaml_content = parts[1].strip()
            markdown_content = parts[2].strip()

            # 解析 YAML
            metadata = yaml.safe_load(yaml_content)

            if not metadata:
                print(f"[SkillManager] 警告: {file_path} YAML 解析失败")
                return None

            # 验证必需字段
            if 'name' not in metadata:
                print(f"[SkillManager] 警告: {file_path} 缺少 'name' 字段")
                return None

            if 'description' not in metadata:
                print(f"[SkillManager] 警告: {file_path} 缺少 'description' 字段")
                return None

            # 解析示例
            examples = []
            if 'examples' in metadata:
                for ex in metadata['examples']:
                    if 'input' in ex and 'output' in ex:
                        examples.append(SkillExample(
                            input=ex['input'],
                            output=ex['output']
                        ))

            # 创建 Skill 对象
            skill = Skill(
                name=metadata.get('name', ''),
                description=metadata.get('description', ''),
                prompt_template=markdown_content,
                input_schema=metadata.get('input_schema', {
                    "type": "object",
                    "properties": {}
                }),
                output_schema=metadata.get('output_schema', {}),
                examples=examples,
                required_tools=metadata.get('required_tools', []),
                version=metadata.get('version', '1.0.0'),
                author=metadata.get('author', ''),
                tags=metadata.get('tags', []),
                skill_dir=file_path.parent
            )

            return skill

        except yaml.YAMLError as e:
            print(f"[SkillManager] YAML 解析错误 ({file_path}): {e}")
            return None
        except Exception as e:
            print(f"[SkillManager] 解析错误 ({file_path}): {e}")
            return None

    def _load_all_skills(self):
        """加载所有技能"""
        if not self.skills_dir.exists():
            print(f"[SkillManager] 技能目录不存在: {self.skills_dir}")
            return

        # 遍历 skills 目录下的子目录
        for item in self.skills_dir.iterdir():
            if item.is_dir():
                skill_md = item / "SKILL.md"
                if skill_md.exists():
                    skill = self._parse_skill_md(skill_md)
                    if skill:
                        self.skills[skill.name] = skill
                        print(f"[SkillManager] 已加载技能: {skill.name}")

    def get_skill(self, name: str) -> Optional[Skill]:
        """获取指定技能"""
        return self.skills.get(name)

    def list_skills(self) -> List[str]:
        """列出所有技能名称"""
        return list(self.skills.keys())

    def get_all_skill_schemas(self) -> List[Dict[str, Any]]:
        """获取所有技能的 LLM 工具 Schema"""
        return [skill.get_tool_schema() for skill in self.skills.values()]

    def prepare_skill_prompt(self, name: str, inputs: Dict[str, Any]) -> str:
        """
        准备技能执行的提示词

        包含：
        1. 技能描述和指令（来自 markdown 内容）
        2. 输入参数填充
        3. Few-shot 示例

        Args:
            name: 技能名称
            inputs: 输入参数

        Returns:
            准备好的提示词
        """
        skill = self.get_skill(name)
        if not skill:
            return f"错误：找不到技能 '{name}'"

        # 构建提示词
        prompt_parts = []

        # 1. 添加技能指令
        prompt_parts.append(f"# 技能: {skill.name}")
        prompt_parts.append(f"\n{skill.description}\n")
        prompt_parts.append("---\n")

        # 2. 添加详细的提示词模板
        if skill.prompt_template:
            prompt_parts.append(skill.prompt_template)
            prompt_parts.append("\n---\n")

        # 3. 添加输入参数
        prompt_parts.append("## 当前任务输入")
        prompt_parts.append("")
        for key, value in inputs.items():
            # 处理代码等长文本
            if isinstance(value, str) and len(value) > 100:
                prompt_parts.append(f"### {key}")
                prompt_parts.append("```")
                prompt_parts.append(value)
                prompt_parts.append("```")
            else:
                prompt_parts.append(f"- **{key}**: {value}")
        prompt_parts.append("")

        # 4. 添加 Few-shot 示例
        if skill.examples:
            prompt_parts.append("## 示例参考")
            prompt_parts.append("")
            for i, example in enumerate(skill.examples, 1):
                prompt_parts.append(f"### 示例 {i}")
                prompt_parts.append("**输入:**")
                prompt_parts.append("```json")
                prompt_parts.append(str(example.input))
                prompt_parts.append("```")
                prompt_parts.append("**输出:**")
                prompt_parts.append("```json")
                prompt_parts.append(str(example.output))
                prompt_parts.append("```")
                prompt_parts.append("")

        # 5. 添加输出版式要求
        prompt_parts.append("## 输出要求")
        prompt_parts.append("")
        if skill.output_schema:
            prompt_parts.append("请按照以下格式输出结果：")
            prompt_parts.append("```json")
            prompt_parts.append(str(skill.output_schema))
            prompt_parts.append("```")
        else:
            prompt_parts.append("请提供详细、结构化的分析结果。")

        return "\n".join(prompt_parts)

    def register_skill(self, skill: Skill):
        """
        手动注册技能

        Args:
            skill: 技能对象
        """
        self.skills[skill.name] = skill
        print(f"[SkillManager] 已注册技能: {skill.name}")

    def reload_skills(self):
        """重新加载所有技能"""
        self.skills.clear()
        self._load_all_skills()


# 创建全局单例
skill_manager = SkillManager()