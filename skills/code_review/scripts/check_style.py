#!/usr/bin/env python3
"""
代码风格检查脚本

用于快速检测代码中的常见风格问题。
可作为 code_review skill 的辅助工具。

使用方法:
    python check_style.py <file_path>
    python check_style.py --code "def foo(): pass"
"""

import argparse
import re
import sys
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class Severity(Enum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    SUGGESTION = "suggestion"


@dataclass
class StyleIssue:
    """风格问题数据类"""
    line: int
    severity: Severity
    description: str
    suggestion: str


class CodeStyleChecker:
    """代码风格检查器"""

    # 常见的魔法数字
    MAGIC_NUMBER_PATTERNS = [
        r'if\s+\w+\s*==\s*\d{2,}',  # if x == 100
        r'while\s+\w+\s*<\s*\d{2,}',  # while x < 100
    ]

    # 命名规范正则
    SNAKE_CASE = re.compile(r'^[a-z][a-z0-9_]*$')
    CAMEL_CASE = re.compile(r'^[a-z][a-zA-Z0-9]*$')
    PASCAL_CASE = re.compile(r'^[A-Z][a-zA-Z0-9]*$')
    UPPER_SNAKE = re.compile(r'^[A-Z][A-Z0-9_]*$')

    def __init__(self, language: str = "python"):
        self.language = language
        self.issues: List[StyleIssue] = []

    def check_line_length(self, lines: List[str], max_length: int = 100) -> None:
        """检查行长度"""
        for i, line in enumerate(lines, 1):
            if len(line) > max_length:
                self.issues.append(StyleIssue(
                    line=i,
                    severity=Severity.MINOR,
                    description=f"行长度超过 {max_length} 字符 (当前: {len(line)})",
                    suggestion="将长行拆分为多行以提高可读性"
                ))

    def check_trailing_whitespace(self, lines: List[str]) -> None:
        """检查行尾空白"""
        for i, line in enumerate(lines, 1):
            if line.rstrip() != line:
                self.issues.append(StyleIssue(
                    line=i,
                    severity=Severity.MINOR,
                    description="行尾存在多余空白字符",
                    suggestion="删除行尾空白字符"
                ))

    def check_naming_convention(self, lines: List[str]) -> None:
        """检查命名规范 (Python)"""
        for i, line in enumerate(lines, 1):
            # 检查函数定义
            func_match = re.search(r'def\s+(\w+)\s*\(', line)
            if func_match:
                name = func_match.group(1)
                if not self.SNAKE_CASE.match(name) and not name.startswith('_'):
                    self.issues.append(StyleIssue(
                        line=i,
                        severity=Severity.MINOR,
                        description=f"函数名 '{name}' 不符合 snake_case 规范",
                        suggestion="Python 函数名应使用 snake_case 命名"
                    ))

            # 检查类定义
            class_match = re.search(r'class\s+(\w+)', line)
            if class_match:
                name = class_match.group(1)
                if not self.PASCAL_CASE.match(name):
                    self.issues.append(StyleIssue(
                        line=i,
                        severity=Severity.MINOR,
                        description=f"类名 '{name}' 不符合 PascalCase 规范",
                        suggestion="Python 类名应使用 PascalCase 命名"
                    ))

    def check_magic_numbers(self, lines: List[str]) -> None:
        """检查魔法数字"""
        for i, line in enumerate(lines, 1):
            # 跳过注释和字符串
            if line.strip().startswith('#') or line.strip().startswith('"'):
                continue

            for pattern in self.MAGIC_NUMBER_PATTERNS:
                if re.search(pattern, line):
                    self.issues.append(StyleIssue(
                        line=i,
                        severity=Severity.SUGGESTION,
                        description="发现魔法数字",
                        suggestion="考虑将数字定义为有意义的常量"
                    ))

    def check_missing_docstring(self, lines: List[str]) -> None:
        """检查缺少文档字符串"""
        for i, line in enumerate(lines, 1):
            # 检查函数定义后是否有 docstring
            if re.search(r'^\s*def\s+\w+\s*\(.*\):\s*$', line):
                if i < len(lines):
                    next_line = lines[i]
                    if not next_line.strip().startswith('"""') and not next_line.strip().startswith("'''"):
                        # 只有当函数体不为空时才报告
                        if next_line.strip() and not next_line.strip().startswith('pass'):
                            self.issues.append(StyleIssue(
                                line=i,
                                severity=Severity.SUGGESTION,
                                description="函数缺少文档字符串",
                                suggestion="添加 docstring 说明函数功能、参数和返回值"
                            ))

    def check_todo_comments(self, lines: List[str]) -> None:
        """检查 TODO/FIXME 注释"""
        for i, line in enumerate(lines, 1):
            if re.search(r'#\s*(TODO|FIXME|XXX|HACK)', line, re.IGNORECASE):
                match = re.search(r'#\s*(TODO|FIXME|XXX|HACK):?\s*(.+)?', line, re.IGNORECASE)
                tag = match.group(1).upper() if match else "TODO"
                self.issues.append(StyleIssue(
                    line=i,
                    severity=Severity.SUGGESTION,
                    description=f"发现 {tag} 注释待处理",
                    suggestion="处理或移除待办注释"
                ))

    def run_checks(self, code: str) -> List[StyleIssue]:
        """运行所有检查"""
        lines = code.split('\n')

        self.check_line_length(lines)
        self.check_trailing_whitespace(lines)
        self.check_naming_convention(lines)
        self.check_magic_numbers(lines)
        self.check_missing_docstring(lines)
        self.check_todo_comments(lines)

        return self.issues


def format_report(issues: List[StyleIssue]) -> str:
    """格式化检查报告"""
    if not issues:
        return "✅ 未发现风格问题！"

    severity_counts = {}
    for issue in issues:
        sev = issue.severity.value
        severity_counts[sev] = severity_counts.get(sev, 0) + 1

    report_lines = [
        "# 代码风格检查报告",
        "",
        "## 问题统计",
        "",
    ]

    for sev, count in sorted(severity_counts.items()):
        report_lines.append(f"- {sev}: {count} 个")

    report_lines.extend([
        "",
        "## 问题详情",
        "",
    ])

    for issue in sorted(issues, key=lambda x: x.line):
        report_lines.extend([
            f"### 行 {issue.line} [{issue.severity.value}]",
            "",
            f"**问题**: {issue.description}",
            "",
            f"**建议**: {issue.suggestion}",
            "",
        ])

    return '\n'.join(report_lines)


def main():
    parser = argparse.ArgumentParser(description='代码风格检查工具')
    parser.add_argument('file', nargs='?', help='要检查的文件路径')
    parser.add_argument('--code', '-c', help='直接传入代码字符串')
    parser.add_argument('--language', '-l', default='python', help='编程语言')
    parser.add_argument('--output', '-o', choices=['text', 'json'], default='text', help='输出格式')

    args = parser.parse_args()

    if args.code:
        code = args.code
    elif args.file:
        with open(args.file, 'r', encoding='utf-8') as f:
            code = f.read()
    else:
        parser.print_help()
        sys.exit(1)

    checker = CodeStyleChecker(language=args.language)
    issues = checker.run_checks(code)

    import json

    if args.output == 'json':
        result = {
            'total_issues': len(issues),
            'issues': [
                {
                    'line': issue.line,
                    'severity': issue.severity.value,
                    'description': issue.description,
                    'suggestion': issue.suggestion
                }
                for issue in issues
            ]
        }
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(format_report(issues))


if __name__ == '__main__':
    main()