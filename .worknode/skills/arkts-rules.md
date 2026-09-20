## 结构化分析结果

基于对 `E:/work/RN/WorkBuddy/externals/skills/arkts-rules/SKILL.md` 的完整分析，以下是该技能的详细解析：

---

### 一、基本信息

| 属性 | 内容 |
|------|------|
| **技能名称** | `arkts-rules` |
| **功能定位** | ArkTS (HarmonyOS) 语言规则与约束参考，用于编写正确的、可编译的 `.ets` 代码 |
| **触发条件** | 编写/编辑 `.ets` 文件、生成 ArkTS 代码、修复 ArkTS 编译错误、TS 迁移到 ArkTS、HarmonyOS 应用开发 |
| **不触发条件** | 纯 TypeScript 项目、通用 JavaScript 问题、非 HarmonyOS 移动开发 |

---

### 二、核心功能

该技能是一份**详尽的 ArkTS 编程规范文档**，主要功能包括：

1. **类型系统约束** — 明确禁止和允许的类型特性
2. **类与对象规范** — 字段初始化、类特性限制、对象字面量规则
3. **函数规范** — 禁止的函数特性、`this` 限制、返回类型要求
4. **变量与表达式** — 表达式限制、Null 安全、异常处理
5. **模块规范** — 导入导出规则、Kit 导入风格
6. **标准库限制** — 禁止使用的 API 列表
7. **编码风格** — 命名规范、格式要求
8. **高性能实践** — 性能优化建议
9. **替代模式速查** — TS → ArkTS 的替代写法对照表

---

### 三、关键参数/约束（十大类别）

#### 1. 类型系统（Type System）

| 禁止特性 | 替代方案 |
|---------|---------|
| `any` / `unknown` | 具体类型或 `Object` / `Record<string, Object>` |
| 结构化类型（鸭子类型） | `extends` 或 `implements` 建立类型关系 |
| 交叉类型 `A & B` | `interface C extends A, B {}` |
| 条件类型 `T extends X ? Y : Z` | 泛型约束 `T extends X` 或函数重载 |
| 映射类型 `{ [P in keyof T]: X }` | `Record<keyof T, X>` |
| 索引签名 `{ [key: string]: T }` | `Record<string, T>` |
| 索引访问类型 `Type['prop']` | 直接写出具体类型 |
| `typeof x` 作为类型 | 写出 x 的实际类型名 |
| `as const` 断言 | 显式类型注解 |
| `this` 作为类型 | 使用具体类名 |
| 类型守卫 `arg is Foo` | `instanceof` + `as` 类型转换 |
| `@ts-ignore` / `@ts-nocheck` / `@ts-expect-error` | **禁止使用**，必须修复类型错误 |
| `type` 别名定义对象类型 | `interface`（`type` 仅可用于函数类型别名） |
| 任意联合类型 `string \| number` | 仅允许 `T \| null`、`T \| null \| undefined`；其他用函数重载或公共父类 |

**允许的工具类型**：仅 `Partial<T>`、`Required<T>`、`Readonly<T>`、`Record<K,V>`（`Partial<T>` 的泛型参数 T 必须为 class 或 interface 类型）

**强制开启的严格检查**：`strictNullChecks`、`strictFunctionTypes`、`strictPropertyInitialization`、`noImplicitReturns`

#### 2. 类与对象（Classes & Objects）

- **字段必须初始化**：声明时初始化、构造函数中初始化、或使用可选属性 `?`、确定赋值断言 `!`
- **禁止的类特性**：
  - 构造器参数属性 `constructor(private x: T)`
  - `#privateField` 私有字段语法 → 用 `private field`
  - 类表达式 `const C = class { }`
  - 运行时修改方法 `obj.foo = bar`
  - `delete obj.prop` → 设为 `null`
  - 原型赋值
  - 多个 static 块（只允许一个）
  - `implements` 一个类（只能 `implements` 接口）
  - 接口继承类（接口只能 `extends` 接口）
  - 声明合并（类型名/变量名/函数名必须全局唯一）
  - 类作为值传递 `let c = MyClass` → 用工厂函数替代

- **对象字面量限制**：
  - 必须有类型上下文（通过 class 或 interface 声明）
  - 不能用于初始化含自定义构造函数的类
  - 不能用于初始化含 `readonly` 字段的类
  - 不能用于初始化含方法（非箭头函数属性）的类
  - 属性名必须是合法标识符（不能用引号括起），但 `Record` 类型的键必须用引号
  - `export default { ... }` 匿名对象被禁止，需封装为类

#### 3. 函数（Functions）

| 禁止特性 | 替代方案 |
|---------|---------|
| `function` 表达式 | 箭头函数 |
| 嵌套函数声明 | `let inner = () => {}` |
| generator 函数 `function*` | `async/await` |
| 参数解构 `function f({x, y})` | 展开为独立参数 |
| 调用签名 `interface { (x: T): R }` | 类型别名 `type F = (x: T) => R` |
| 构造签名 `new (x: T) => R` | 工厂函数 |
| `.apply()` / `.call()` | 直接调用或展开参数 |
| `.bind(this)` | 箭头函数 |
| 函数上定义属性 | 不支持 |

**`this` 限制**：仅在实例方法中允许使用 `this`，独立函数和静态方法中禁止使用

#### 4. 变量与表达式（Variables & Expressions）

| 禁止特性 | 替代方案 |
|---------|---------|
| `var` | `let` 或 `const` |
| 解构声明 `let {x, y} = obj` | 手动展开 |
| 解构赋值 `[a, b] = [b, a]` | 使用临时变量交换 |
| `for...in` | `for...of` 或索引 `for` 循环，配合 `Object.entries()` |
| `in` 操作符 | `instanceof` 或 `Object.keys()` 检查 |
| 对象展开 `{...obj}` | 手动逐属性拷贝 |
| 隐式类型转换 `+'5'` / `-'3'` | `Number.parseFloat('5')` / `Number.parseInt('3')` |
| `throw 'error'` / `throw 4` | `throw new Error('error')` |
| 逗号运算符（`for` 循环外） | 拆分为独立语句 |
| `Symbol()`（`Symbol.iterator` 除外） | 不支持 |
| `with` 语句 | 不支持 |
| `new.target` | 不支持 |
| `globalThis` | import/export 共享，或单例模式 |
| `eval()` | 不支持 |
| `obj['prop']` 索引访问 | `obj.prop` 点访问 |

**Null 安全**：
- 非空类型不能赋 `null`（必须用联合类型 `T | null`）
- 支持可选链 `?.` 和非空断言 `!`

**catch 语句**：参数不能带类型，需用 `as` 转换

**展开运算符**：仅限于数组/TypedArray，用于 rest 参数和数组字面量中复制数组。**不能展开对象**

#### 5. 模块（Modules）

| 禁止特性 | 替代方案 |
|---------|---------|
| `require('mod')` | `import * as m from 'mod'` |
| `export = X` | `export default X` 或命名导出 |
| `declare module 'x'` 环境声明 | 不支持 |
| 模块名通配符 | 不支持 |
| UMD | 不支持 |
| import 断言 | 不支持 |
| `.ts`/`.js` 文件导入 `.ets` | 不允许，`.ets` 可导入 `.ts` |
| import 语句不在文件顶部 | 所有 import 必须在最前面 |
| `import *` 导入整个 Kit | 使用命名导入减少包体积 |
| `import type { A }` | 直接用 `import { A }` |
| 副作用导入 `import 'module'` | 改用动态 `import()` |
| 命名空间中写非声明语句 | 将执行语句包装到函数中 |

**Kit 导入风格**：
```typescript
// 推荐
import { UIAbility } from '@kit.AbilityKit';

// 兼容
import UIAbility from '@ohos.app.ability.UIAbility';
```

**动态导入**：`ESObject` 仅用于 JS/TS 互操作场景，其他场景禁止使用

#### 6. 标准库限制

**禁止使用的 API**：
- `eval()`
- `Object.assign`、`Object.create`、`Object.defineProperty`、`Object.freeze`、`Object.fromEntries`、`Object.getPrototypeOf`、`Object.setPrototypeOf` 等（`Object.keys()`/`Object.values()`/`Object.entries()` 允许）
- 大部分 `Reflect` 方法
- 所有 `Proxy` handler 方法
- `Function.apply`、`Function.call`、`Function.bind`
- 正则字面量 `/pattern/flags` → 用 `new RegExp('pattern', 'flags')`

#### 7. 编码风格要求

| 类型 | 规范 |
|------|------|
| 类名/枚举名/命名空间名 | `UpperCamelCase` |
| 变量名/方法名/参数名 | `lowerCamelCase` |
| 常量/枚举值 | `UPPER_SNAKE_CASE` |
| 布尔变量 | 加 `is`/`has`/`can`/`should` 前缀，避免否定命名 |
| 缩进 | 2 空格（换行缩进 4 空格），禁止 tab |
| 行宽 | 不超过 120 字符 |
| 字符串 | 使用单引号 |
| 数组类型 | 用 `T[]` 而非 `Array<T>` |
| 浮点数 | 小数点前后都写 `0`（`0.5` 非 `.5`） |
| 变量声明 | 每行只声明一个变量 |
| `if`/`for`/`while` | 始终使用大括号 |
| `else`/`catch` | 与 `}` 同行 |
| 对象字面量 | 属性超过 4 个时每个属性换行 |

#### 8. 高性能实践

- 用 `const` 声明不变量
- 避免 number 整型/浮点型混用
- 数值计算避免溢出 INT32 范围
- 循环中提取不变量到循环外
- 用参数传递替代闭包捕获
- 避免可选参数，用默认参数值替代
- 数值数组用 `TypedArray`（如 `Int8Array`、`Float32Array`）
- 避免稀疏数组和联合类型数组
- 避免频繁抛异常，用返回值表示错误
- 避免使用 `ESObject`（仅用于 TS/JS 互操作）
- 数组遍历优先用 `map`/`filter`/`forEach` 等方法

#### 9. 常见替代模式速查表

```
TS 写法                              → ArkTS 替代
─────────────────────────────────────────────────────────
any / unknown                        → 具体类型 或 Object
var x                                → let x
obj['prop']                          → obj.prop
{ x: 1 } (无类型字面量)               → 声明 class/interface 后标注类型
type T = { x: number }               → interface T { x: number }
A & B                                → interface C extends A, B {}
let f = function() {}                → let f = () => {}
function outer() { function inner(){} } → let inner = () => {}
for (let k in obj)                   → for (let e of Object.entries(obj))
let {x, y} = obj                     → let x = obj.x; let y = obj.y;
[a, b] = [b, a]                      → let tmp = a; a = b; b = tmp;
delete obj.prop                      → obj.prop = null
arg is Foo                           → arg instanceof Foo + as Foo
require('mod')                       → import ... from 'mod'
<Type>value                          → value as Type
throw 'error'                        → throw new Error('error')
constructor(private x: T)            → 字段声明在类体 + 构造函数赋值
{...obj} 展开对象                     → 手动拷贝属性
/regex/g                             → new RegExp('regex', 'g')
+'5' (隐式转换)                       → Number.parseFloat('5')
catch (e: Error)                     → catch (e) { let err = e as Error; }
globalThis.x                         → 单例类模式 或 import/export
obj.method.bind(this)                → () => this.method()
@ts-ignore / @ts-nocheck             → 禁止，必须修复类型错误
string | number (任意联合)            → 函数重载 或 公共父类/接口
import type { A }                    → import { A }
import 'module' (副作用导入)          → 动态 import()
let c = MyClass (类作为值)            → 工厂函数
```

#### 10. 全局 Singleton 模式（替代 `globalThis`）

提供标准单例实现模板：
```typescript
export class GlobalContext {
  private constructor() {}
  private static instance: GlobalContext;
  private _objects = new Map<string, Object>();

  public static getContext(): GlobalContext {
    if (!GlobalContext.instance) {
      GlobalContext.instance = new GlobalContext();
    }
    return GlobalContext.instance;
  }

  public getObject(value: string): Object | undefined {
    return this._objects.get(value);
  }

  public setObject(key: string, objectClass: Object): void {
    this._objects.set(key, objectClass);
  }
}
```

---

### 四、使用场景

| 场景 | 说明 |
|------|------|
| **代码生成** | 生成 `.ets` 文件时，确保代码符合 ArkTS 规范 |
| **代码审查** | 审查 ArkTS 代码时，对照规则检查潜在问题 |
| **错误修复** | 遇到 ArkTS 编译错误时，查找替代写法 |
| **TS 迁移** | 将 TypeScript 代码迁移到 ArkTS 时的参考指南 |
| **学习参考** | 了解 ArkTS 与 TypeScript 的差异 |

---

### 五、核心设计哲学

> **ArkTS = TypeScript - 动态特性 + 更严格的静态类型**

1. **假设所有 TS 动态特性都不可用**：生成代码时，以最严格的静态类型假设为基础
2. **编译期安全优先**：所有规则都是为了确保 AOT 编译成功
3. **显式优于隐式**：要求显式类型注解、显式初始化、显式导入
4. **禁止运行时动态特性**：eval、Proxy、Reflect、动态属性访问等都被禁止
5. **类型即契约**：通过接口和类建立严格的类型关系，禁止鸭子类型

---

### 六、与 WorkBuddy 的集成关系

该技能文件位于 `E:/work/RN/WorkBuddy/externals/skills/arkts-rules/SKILL.md`，是 WorkBuddy 技能管理系统的一部分。根据 `CLAUDE.md` 的描述：

- **触发机制**：当用户涉及 ArkTS、HarmonyOS 代码、`.ets` 文件等关键词时，AI 会自动加载此技能上下文
- **使用方式**：通过 `claude` CLI 的 `--session-id` 和 `--resume` 参数，为每个项目维护独立的 AI 会话
- **技能管理**：由 `core/skill_manager.py` 负责发现、同步和管理技能文件

---

### 七、总结

`arkts-rules` 是一个**高度结构化的编程规范技能**，它将 ArkTS 与 TypeScript 的差异系统化、条理化，提供了：

1. ✅ **清晰的禁止/允许清单**（表格形式）
2. ✅ **正确的代码示例**（对比错误和正确写法）
3. ✅ **快速参考速查表**（TS → ArkTS 替代模式）
4. ✅ **实际代码模板**（Singleton 模式示例）

该技能的核心价值在于：**帮助 AI 在生成或审查 ArkTS 代码时，避免使用 TypeScript 的动态特性，确保生成的代码能够顺利通过 ArkTS 的严格 AOT 编译**。