# 代码风格指南参考

本文档作为 `code_review` skill 的参考资源，提供常见编程语言的代码风格规范。

## Python 代码风格

### 命名规范

| 类型 | 命名风格 | 示例 |
|-----|---------|------|
| 模块 | snake_case | `my_module.py` |
| 包 | snake_case | `my_package` |
| 类 | PascalCase | `MyClass` |
| 函数 | snake_case | `def my_function():` |
| 方法 | snake_case | `def my_method(self):` |
| 变量 | snake_case | `my_variable` |
| 常量 | UPPER_SNAKE_CASE | `MAX_CONNECTIONS` |
| 私有属性 | _leading_underscore | `_private_attr` |
| 名称修饰 | __double_underscore | `__mangled_name` |

### 文档字符串规范

```python
def calculate_area(width: float, height: float) -> float:
    """计算矩形面积。

    Args:
        width: 矩形的宽度，单位为米。
        height: 矩形的高度，单位为米。

    Returns:
        矩形的面积，单位为平方米。

    Raises:
        ValueError: 当宽度或高度为负数时抛出。

    Examples:
        >>> calculate_area(3.0, 4.0)
        12.0
    """
    if width < 0 or height < 0:
        raise ValueError("宽度和高度必须为非负数")
    return width * height
```

### 类型注解

```python
from typing import List, Dict, Optional, Union, Callable

# 基本类型注解
def greet(name: str) -> str:
    return f"Hello, {name}"

# 可选类型
def find_user(user_id: int) -> Optional[dict]:
    ...

# 联合类型
def process(value: Union[str, int]) -> str:
    ...

# 集合类型
def get_names(users: List[dict]) -> List[str]:
    ...

# 字典类型
def get_config() -> Dict[str, Union[str, int]]:
    ...

# 回调类型
def execute(callback: Callable[[int], str]) -> str:
    ...
```

---

## JavaScript/TypeScript 代码风格

### 命名规范

| 类型 | 命名风格 | 示例 |
|-----|---------|------|
| 文件 | camelCase 或 PascalCase | `myComponent.tsx` |
| 类 | PascalCase | `MyClass` |
| 接口 | PascalCase | `IUser` 或 `User` |
| 函数 | camelCase | `function myFunction() {}` |
| 变量 | camelCase | `const myVariable = 1;` |
| 常量 | UPPER_SNAKE_CASE | `const MAX_ITEMS = 100;` |
| 私有属性 | #前缀 (ES2022) | `#privateField` |

### TypeScript 类型定义

```typescript
// 接口定义
interface User {
  id: number;
  name: string;
  email: string;
  role?: 'admin' | 'user';  // 可选属性与联合类型
}

// 类型别名
type UserRole = 'admin' | 'user' | 'guest';

// 泛型函数
function getFirstItem<T>(items: T[]): T | undefined {
  return items[0];
}
```

---

## Java 代码风格

### 命名规范

| 类型 | 命名风格 | 示例 |
|-----|---------|------|
| 类 | PascalCase | `MyClass` |
| 接口 | PascalCase | `MyInterface` |
| 方法 | camelCase | `myMethod()` |
| 变量 | camelCase | `myVariable` |
| 常量 | UPPER_SNAKE_CASE | `MAX_VALUE` |
| 包 | 全小写 | `com.example.myapp` |

---

## 通用最佳实践

### 1. 函数设计原则

- **单一职责**: 每个函数只做一件事
- **参数限制**: 参数不超过3-4个，超过则使用对象包装
- **函数长度**: 通常不超过20-30行
- **嵌套深度**: 不超过3层

### 2. 注释规范

```python
# ❌ 不好的注释 - 描述做了什么
i = i + 1  # 将 i 加 1

# ✅ 好的注释 - 解释为什么
# 使用二分查找而非线性搜索，因为列表已排序，时间复杂度从 O(n) 降为 O(log n)
index = binary_search(sorted_list, target)

# ✅ TODO 注释格式
# TODO(author): 这里可以优化为异步处理 - 2024-01-15
```

### 3. 代码复杂度指标

| 指标 | 良好 | 可接受 | 需改进 |
|-----|------|-------|-------|
| 圈复杂度 | ≤10 | 11-20 | >20 |
| 认知复杂度 | ≤15 | 16-25 | >25 |
| 函数行数 | ≤20 | 21-50 | >50 |
| 类行数 | ≤200 | 201-500 | >500 |

### 4. 安全检查清单

- [ ] 输入验证和清理
- [ ] SQL 注入防护
- [ ] XSS 防护
- [ ] 敏感数据加密
- [ ] 权限检查
- [ ] 错误处理不暴露敏感信息
- [ ] 日志不记录敏感数据

---

## 参考资料

- [PEP 8 - Python 风格指南](https://peps.python.org/pep-0008/)
- [Google Python 风格指南](https://google.github.io/styleguide/pyguide.html)
- [Airbnb JavaScript 风格指南](https://github.com/airbnb/javascript)
- [Google Java 风格指南](https://google.github.io/styleguide/javaguide.html)