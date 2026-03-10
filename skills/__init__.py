"""
Skills 模块

Skills是Agent的高级能力模块，与基础工具有本质区别：
- Tools: 单一、原子操作
- Skills: 复杂、多步骤能力，包含提示词模板和Few-shot示例

主要组件：
- skill_manager: 技能管理器，负责加载和管理所有技能
- Skill: 技能数据类
"""

from .skill_manager import SkillManager, Skill, SkillExample, skill_manager

__all__ = [
    'SkillManager',
    'Skill',
    'SkillExample',
    'skill_manager'
]