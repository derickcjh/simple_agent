---
name: code_review
description: 专业代码审查技能，分析代码质量、发现潜在问题并提供改进建议
version: 1.0.0
author: simple_agent
tags:
  - code-quality
  - review
  - best-practices
input_schema:
  type: object
  properties:
    code:
      type: string
      description: 需要审查的代码内容
    language:
      type: string
      description: 编程语言
      default: auto
    focus_areas:
      type: array
      items:
        type: string
        enum:
          - quality
          - security
          - performance
          - readability
          - best-practices
      description: 重点审查领域
      default:
        - quality
        - security
        - performance
        - readability
        - best-practices
  required:
    - code
output_schema:
  type: object
  properties:
    quality_score:
      type: number
      minimum: 1
      maximum: 10
      description: 代码质量评分
    issues:
      type: array
      items:
        type: object
        properties:
          severity:
            type: string
            enum:
              - critical
              - major
              - minor
              - suggestion
          line:
            type: integer
          description:
            type: string
          suggestion:
            type: string
    summary:
      type: string
      description: 审查总结
examples:
  - input:
      code: "def add(a,b): return a+b"
      language: "python"
    output:
      quality_score: 7
      issues:
        - severity: minor
          line: 1
          description: 缺少类型注解
          suggestion: "def add(a: int, b: int) -> int: return a+b"
        - severity: suggestion
          line: 1
          description: 缺少函数文档字符串
          suggestion: 添加 docstring 说明函数功能
      summary: 代码简洁有效，但缺少类型注解和文档
---

# Code Review Skill

专业的代码审查技能，用于分析代码质量、发现潜在问题并提供改进建议。

## 功能概述

此技能将对代码进行多维度审查：

1. **代码质量** - 结构清晰度、命名规范、代码复杂度
2. **安全性** - 潜在的安全漏洞、敏感信息暴露
3. **性能** - 算法效率、资源使用、优化机会
4. **可读性** - 代码风格、注释质量、易理解性
5. **最佳实践** - 语言特定规范、设计模式、反模式检测

## 使用方法

### 基本调用

```
/skill:code_review code="your code here" language="python"
```

### 指定关注领域

```
/skill:code_review code="your code" focus_areas=["security", "performance"]
```

## 审查流程

```
┌─────────────────────────────────────────────────────┐
│              Code Review 流程                        │
├─────────────────────────────────────────────────────┤
│                                                     │
│  1. 代码解析                                        │
│     ├── 语法分析                                    │
│     ├── 识别语言特性                                │
│     └── 构建代码结构树                              │
│                                                     │
│  2. 多维度分析                                      │
│     ├── 质量检查                                    │
│     ├── 安全扫描                                    │
│     ├── 性能评估                                    │
│     └── 风格检查                                    │
│                                                     │
│  3. 问题识别                                        │
│     ├── 严重问题 (critical)                         │
│     ├── 主要问题 (major)                            │
│     ├── 次要问题 (minor)                            │
│     └── 改进建议 (suggestion)                       │
│                                                     │
│  4. 输出报告                                        │
│     ├── 质量评分                                    │
│     ├── 问题列表                                    │
│     └── 改进建议                                    │
│                                                     │
└─────────────────────────────────────────────────────┘
```

## 问题严重级别说明

| 级别 | 说明 | 处理优先级 |
|-----|------|----------|
| critical | 严重安全漏洞或致命错误 | 立即修复 |
| major | 重要问题，可能影响功能 | 尽快修复 |
| minor | 次要问题，代码质量改进 | 计划修复 |
| suggestion | 优化建议，可采纳 | 根据情况决定 |

## 依赖资源

### 脚本文件
- `scripts/check_style.py` - 代码风格检查脚本

### 参考文档
- `references/style_guide.md` - 代码风格指南

### 资源文件
- `assets/report_template.md` - 审查报告模板

## 注意事项

1. 大段代码建议分段审查以获得更详细的分析
2. 对于特定框架代码，可在 `language` 参数中指明框架名称
3. 审查结果仅供参考，最终决定权在开发者

## 示例输出

```json
{
  "quality_score": 8,
  "issues": [
    {
      "severity": "major",
      "line": 15,
      "description": "SQL查询存在注入风险",
      "suggestion": "使用参数化查询替代字符串拼接"
    },
    {
      "severity": "minor",
      "line": 23,
      "description": "变量命名不清晰",
      "suggestion": "将 'x' 改为更具描述性的名称如 'user_count'"
    }
  ],
  "summary": "代码整体结构良好，但存在安全隐患需要优先处理"
}
```