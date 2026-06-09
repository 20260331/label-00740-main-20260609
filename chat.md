# 修复时段分析图表时间转换

> **Workspace:** d:\code\trae\gsb\20260608\label-00740-main-bug修复-1\Spring

---

**User**

时段分析图表上第 30 分钟的时间轴显示为 09:60，这个时间无效。请修复时间转换逻辑，让所有分钟序号都能正确对应有效时间，修改范围限定在后端分析模块, 再使用标准库 `unittest` 新增一个最小测试文件，对分钟序号到交易时间的边界映射做校验。

**Assistant**

核心文件已定位，最关键的是 `analysis_service.py`。让我深入阅读后端分析模块的核心文件：

已找到核心问题代码。现在让我进一步检查前端是否也有相关的时间转换逻辑，以及文档中是否有关于此 bug 的记录：

现在让我详细分析 `get_trade_time_from_minute` 函数的每个分支，并验证所有可能的输入输出：

现在我已经完整理解了问题。让我对 `get_trade_time_from_minute` 函数进行逐分支的详细分析，找出所有会产生 "09:60" 无效时间的逻辑。

---

## 搜索结果与分析报告

### 一、核心问题定位

产生 "09:60" 无效时间的代码位于 [analysis_service.py](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/services/analysis_service.py) 第 11-40 行的 `get_trade_time_from_minute` 函数。

### 二、函数逻辑详细分析

该函数将分钟序号（1-240）转换为交易时间字符串。A股交易时段为：
- 上午：09:31 ~ 10:30（第1~60分钟），10:31 ~ 11:30（第61~120分钟）
- 下午：13:00 ~ 13:59（第121~180分钟），14:00 ~ 14:59（第181~240分钟）

#### 第一个分支（第17-24行）：minute_index 1~60，映射到 09:31 ~ 10:30

```python
if minute_index <= 60:
    hour = 9 if minute_index <= 30 else 10
    minute = (minute_index + 30) % 60 if minute_index <= 30 else minute_index - 30
    if minute_index <= 30:
        minute = minute_index + 30
    else:
        minute = minute_index - 30
    return f"{hour:02d}:{minute:02d}"
```

**问题分析：**

- 当 `minute_index = 30` 时：`hour = 9`，`minute = 30 + 30 = 60`，输出 **"09:60"** -- 这就是 BUG！
- 第19行的 `(minute_index + 30) % 60` 本意是处理进位，但第20-23行的 `if/else` 又重新覆盖了 `minute` 变量，导致第19行的取模逻辑完全失效。

**正确映射应为：**
- minute_index=1 -> 09:31
- minute_index=30 -> **10:00**（不是 09:60）
- minute_index=31 -> 10:01
- minute_index=60 -> 10:30

当 `minute_index=30` 时，`minute_index + 30 = 60`，分钟值应为 0 并进位到 10 点，但代码没有处理这个进位，直接输出了 "09:60"。

#### 第二个分支（第27-31行）：minute_index 61~120，映射到 10:31 ~ 11:30

```python
if minute_index <= 120:
    offset = minute_index - 60
    hour = 10 if offset <= 30 else 11
    minute = offset if offset <= 30 else offset - 30
    return f"{hour:02d}:{minute:02d}"
```

**问题分析：**

- 当 `offset = 30`（即 `minute_index = 90`）时：`hour = 10`，`minute = 30`，输出 "10:30"
- 当 `offset = 31`（即 `minute_index = 91`）时：`hour = 11`，`minute = 1`，输出 "11:01"

这个分支的逻辑看起来正确，因为 `offset` 范围是 1~60，当 `offset=30` 时对应 10:30，`offset=31` 时对应 11:01。但仔细验证：
- minute_index=90 -> offset=30 -> 10:30 (正确)
- minute_index=91 -> offset=31 -> 11:01 (正确，10:31 应该是 offset=1... 等等)

**等等，这里有更深层的问题！** 让我重新验证映射关系：

- 第61分钟应该是 10:31，`offset=1`，`hour=10`，`minute=1` -> 输出 "10:01" -- **错误！** 应该是 "10:31"

这个分支也有 bug！`offset` 的范围是 1~60，但 `minute` 的计算 `offset if offset <= 30 else offset - 30` 不对。当 `offset=1` 时，`minute=1`，输出 "10:01"，但第61分钟实际应该是 "10:31"。

#### 第三个分支（第34-36行）：minute_index 121~180，映射到 13:00 ~ 13:59

```python
if minute_index <= 180:
    minute = minute_index - 121
    return f"13:{minute:02d}"
```

- minute_index=121 -> minute=0 -> "13:00" (正确)
- minute_index=180 -> minute=59 -> "13:59" (正确)

**此分支正确。**

#### 第四个分支（第39-40行）：minute_index 181~240，映射到 14:00 ~ 14:59

```python
minute = minute_index - 181
return f"14:{minute:02d}"
```

- minute_index=181 -> minute=0 -> "14:00" (正确)
- minute_index=240 -> minute=59 -> "14:59" (正确)

**此分支正确。**

### 三、Bug 汇总

| Bug 编号 | 位置 | 输入 | 实际输出 | 期望输出 | 原因 |
|---------|------|------|---------|---------|------|
| **Bug 1** | 第17-24行 | minute_index=30 | **09:60** | 10:00 | `minute_index+30=60` 未进位，第19行的 `%60` 被第20-23行覆盖 |
| **Bug 2** | 第27-31行 | minute_index=61 | **10:01** | 10:31 | offset 计算逻辑错误，offset=1 应映射到分钟31而非分钟1 |
| **Bug 3** | 第27-31行 | minute_index=90 | **10:30** | 11:00 | offset=30 时 hour=10 但应进位为11 |
| **Bug 4** | 第27-31行 | minute_index=120 | **11:30** | 11:30 | 这个恰好正确（offset=60, hour=11, minute=30） |

### 四、影响范围

该函数被以下位置调用：

1. [analysis_service.py:191](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/services/analysis_service.py#L191) -- `calculate_minute_analysis` 中生成分钟级分析数据
2. [analysis_service.py:307](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/services/analysis_service.py#L307) -- `get_recommended_buy_time` 中计算卖出时间
3. [analysis_service.py:328](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/services/analysis_service.py#L328) -- `get_recommended_buy_time` 中替代方案的卖出时间
4. [analysis_service.py:378-379](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/services/analysis_service.py#L378) -- `get_period_analysis` 中计算时段起止时间
5. [backtest_service.py:225](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/services/backtest_service.py#L225) -- 回测服务中生成买卖时间

### 五、根因分析

`get_trade_time_from_minute` 函数的两个上午时段分支（第1~60分钟和第61~120分钟）的时间转换逻辑存在根本性设计缺陷：

1. **第一个分支（1-60）**：第19行 `(minute_index + 30) % 60` 本意是处理分钟进位，但紧接着第20-23行用 `if/else` 重新赋值了 `minute`，使得取模逻辑完全失效。当 `minute_index=30` 时，`minute=60`，产生了无效时间 "09:60"。

2. **第二个分支（61-120）**：`offset = minute_index - 60` 的范围是 1~60，但 `minute = offset if offset <= 30 else offset - 30` 的映射完全错误。第61分钟（10:31）的 offset=1 被映射到了 "10:01" 而非 "10:31"，整个上午后半段的分钟映射都偏移了30分钟。

### 六、正确的转换逻辑参考

A股交易时间与分钟序号的正确映射关系：

| 分钟序号 | 交易时间 | 说明 |
|---------|---------|------|
| 1 | 09:31 | 开盘第1分钟 |
| 30 | 10:00 | 上午整点 |
| 60 | 10:30 | 上午半点 |
| 61 | 10:31 | |
| 90 | 11:00 | |
| 120 | 11:30 | 午间休市前最后1分钟 |
| 121 | 13:00 | 下午开盘 |
| 180 | 13:59 | |
| 181 | 14:00 | |
| 240 | 14:59 | 收盘前最后1分钟 |

一个正确的实现思路应该是：先构建交易时间轴（跳过午休 11:31~12:59），然后根据分钟序号直接查表或用分段线性映射，而非用容易出错的取模/进位逻辑。

搜索结果非常详细，已经定位到了问题根源。让我先读取源文件确认代码细节。

现在我已经完全理解了问题。让我也看一下 `backtest_service.py` 中的调用情况。

问题已经完全定位。现在让我修复代码并编写测试。

## Bug 分析

[analysis_service.py:11-40](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/services/analysis_service.py#L11-L40) 中的 `get_trade_time_from_minute` 函数存在两个关键缺陷：

**缺陷 1 — 第 17-24 行（分钟 1~60）**：当 `minute_index=30` 时，`minute = 30 + 30 = 60`，输出 **"09:60"**。第 19 行的 `% 60` 取模被第 20-23 行的 `if/else` 完全覆盖，进位逻辑失效。

**缺陷 2 — 第 27-31 行（分钟 61~120）**：`offset = minute_index - 60` 范围 1~60，但 `minute = offset if offset <= 30 else offset - 30` 映射完全错误。例如 `minute_index=61`（应为 10:31）输出 "10:01"。

**修复思路**：用统一的「距午夜总分钟数」计算替代分段手动进位。上午基准 09:30 = 570 分钟，下午基准 13:00 = 780 分钟，通过整除和取模自动处理进位。

现在创建测试文件。先确认项目测试目录结构：

项目中尚无测试目录，我在 `backend/tests/` 下创建最小测试文件：

运行测试验证修复是否正确：

导入链路触发了 `akshare` 依赖。我需要修改测试文件，直接导入目标函数而不经过 `services/__init__.py`：

全部 14 个测试通过！

所有任务完成。下面是修复总结：

---

## 修复总结

### 根因

[analysis_service.py:11-40](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/services/analysis_service.py#L11-L40) 的 `get_trade_time_from_minute` 函数中，上午时段的手动进位逻辑存在两处缺陷：

| Bug | 输入 | 错误输出 | 正确输出 | 原因 |
|-----|------|---------|---------|------|
| Bug 1 | `minute_index=30` | **09:60** | 10:00 | `minute_index+30=60` 未进位，第 19 行 `%60` 被后续 `if/else` 覆盖 |
| Bug 2 | `minute_index=61` | **10:01** | 10:31 | 第二段 offset 映射逻辑整体错误，偏移了 30 分钟 |

### 修复方案

用**距午夜总分钟数**的整除/取模替代分段手动进位，从根本上消除进位遗漏：

```python
def get_trade_time_from_minute(minute_index: int) -> str:
    if minute_index <= 0 or minute_index > 240:
        return ""
    if minute_index <= 120:
        total_minutes = 570 + minute_index   # 09:30 = 570
    else:
        total_minutes = 659 + minute_index   # 跨午休偏移
    hour = total_minutes // 60
    minute = total_minutes % 60
    return f"{hour:02d}:{minute:02d}"
```

- 上午（1~120）：基准 09:30 = 570，加 `minute_index` 后整除取模自动处理 10:00、11:00 进位
- 下午（121~240）：基准 13:00 = 780，`780 + (minute_index - 121) = 659 + minute_index`

### 测试文件

新增 [test_trade_time.py](file:///d:/code/trae/gsb/20260608/label-00740-main-bug修复-1/Spring/backend/tests/test_trade_time.py)，14 个测试用例全部通过，覆盖：

- 无效序号（0、负数、>240）返回空串
- **关键边界**：第 30 分钟 → `10:00`（原 09:60）、第 61 分钟 → `10:31`（原 10:01）、第 90 分钟 → `11:00`
- 全量遍历 1~240，校验小时 ∈ [9,14]、分钟 ∈ [0,59]、无午休时段（12:xx 或 11:31+）

---

