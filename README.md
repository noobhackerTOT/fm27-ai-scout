# FM27 AI 球探 · 胜利贡献分析

本地工具：读取你的 Football Manager 27 `.fm` 存档，用公开研究 **FM Match Lab Study 13b** 的固定系数计算球员「胜利贡献分」，并在浏览器里做排名、详情拆解、对比与导出。

> 系数写死在代码里，**不由模型学习**。本工具只监听 `127.0.0.1`，数据留在本机。

## 系统要求

- Windows 10/11（也可用 macOS / Linux）
- **Python 3.12 或更高**（fmsave 0.18.1 要求；推荐 3.13）
- 一份 FM26 / FM27 存档（`.fm`）。已验证 build：`27.0.0+2486695`

## 安装与启动（Windows）

1. 解压本文件夹到任意位置（路径最好不要有奇怪的权限限制）。
2. 双击 **`start.bat`**。
3. 脚本会：检查 Python → 创建 `.venv` → 安装依赖 → 启动服务 → 打开浏览器。
4. 地址：<http://127.0.0.1:8765/>

关闭黑色命令行窗口即停止服务。

### 手动启动（任意系统）

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
```

## 如何导入存档

1. 打开页面左侧 **导入存档**。
2. 拖入或选择 `.fm` 文件；也可填写本机绝对路径。
3. 常见默认目录：

   `文档\Sports Interactive\Football Manager 27\games`

   完整示例：

   `C:\Users\你的用户名\Documents\Sports Interactive\Football Manager 27\games\xxx.fm`

4. 解析成功后会显示：游戏版本 / build、是否已验证、游戏内日期、球员数。
5. 若 build 不是 `27.0.0+2486695`，页面会给出 **未验证版本** 警告——仍可能可读，但属性可能有误，请谨慎使用分数。

没有存档时，可点 **查看示例数据**（虚构球员，页面有醒目「示例」标记）。

## 功能一览

| 页面 | 说明 |
|------|------|
| 导入存档 | 上传 / 路径解析；SQLite 快照可切换、删除 |
| 胜利贡献排名 | 按位置标签筛选；姓名/俱乐部、年龄、周薪、身价、合同到期；分页；导出 CSV（UTF-8 BOM） |
| 球员详情 | 各位置分数、属性×系数拆解、原始属性、CA/PA、合同 |
| 球员对比 | 2–3 人 |
| 权重来源 | 系数表、研究链接、未测位置借用规则、局限 |

默认进入 **中后卫** 标签。「场上球员」不含门将（门将系数口径不同，请切到「门将」）。

## 位置映射规则

Study 13b 直接覆盖：

- 门将 ← `GK`
- 边后卫/边翼卫 FB ← `DL`, `DR`, `WBL`, `WBR`
- 中后卫 CB ← `DC`
- 防守型中场 DM ← `DM`
- 攻击型中场/边锋 AM ← `AML`, `AMR`
- 前锋 ST ← `STC`

**未被研究单独测试、借用最近组（界面会标注）：**

| 存档位置码 | 借用 | 原因 |
|------------|------|------|
| `SW` | CB | 清道夫，防守中轴 |
| `MC` | DM | 中场中路，偏防守属性口径 |
| `AMC` | AM | Gegenpress 测的是边路；Catenaccio 曾把中央 AM 归入 AM 组 |
| `ML` / `MR` | AM | 边路中场，借用边路进攻组 |

「能踢的位置」= fmsave `natural_positions`（评分 ≥18）∪ `accomplished_positions`（15–17），映射到上述分组后去重。最佳位置 = 能踢分组中贡献分最高者。

## 联赛 / 国家字段说明

- 存档**不存储国家名称或比赛/联赛名称**。
- 俱乐部只有 `nation_id`（该俱乐部所在国家联赛的内部 ID）。
- 因此本工具提供 **俱乐部名筛选**，不编造联赛名；API 可列出 `club_nation_id`，但没有可读国名。

## 常见问题

**Q: 提示不是有效存档 / 解析失败？**  
确认扩展名是 `.fm`，文件完整（不要只拷了快捷方式），且为 FM26/27。极小或损坏的文件会被拒绝。

**Q: 未验证版本能用吗？**  
fmsave 可能仍能读，但布局可能变化。页面会警告；分数仅供参考。

**Q: 为什么门将分数普遍比场上球员高？**  
门将系数基于**实际积分**，场上球员基于**期望积分**，口径不同，不要混排比较。请用各自的位置标签。

**Q: 依赖安装失败？**  
检查网络与 Python 版本；可手动执行 `pip install -r requirements.txt`。公司代理需自行配置 pip。

**Q: 数据存在哪？**  
`data/snapshots.sqlite3` 与 `data/uploads/`。删除整个 `data` 文件夹即可清空。

## 开发与测试

```bash
source .venv/bin/activate
pytest -q
```

单元测试使用构造的 Player 替身验证字段映射与分数（含 CB=18.05、GK=25.10）。**本发行包未附带真实 FM 存档**，因此没有用真实 `.fm` 做过解析验证。

## 研究来源

- [Study 13b: value by position (random)](https://github.com/caiograco289/Fm-Match-Lab/blob/main/docs/studies/13b-value-by-position-random.md)
- 存档读取：[fmsave](https://pypi.org/project/fmsave/) 0.18.1

## 已知限制

- 线性近似；弹跳在低段可能被高估。
- 只覆盖研究确认的少数属性；两套战术。
- MC/AMC/ML/MR/SW 借用系数。
- 无联赛名；国家仅有内部 ID。
- 浏览器上传大存档受内存限制；超大存档优先用「本机路径」解析。

## 参考的 skill（本次优化）

本仓库界面与性能改动参考了以下公开 skill，并按各自方法落地（非仅挂名）：

| Skill | 来源 | 用在何处 |
|-------|------|----------|
| **frontend-design** | [anthropics/skills](https://github.com/anthropics/skills) · `frontend-design` | 先写视觉方案（`DESIGN.md`）：球探战术板色板/字体/密度原则；避开通用 AI 审美默认项后再改 `frontend/index.html` |
| **frontend-ui-engineering** | [addyo/agent-skills](https://github.com/addyo/agent-skills) · Addy Osmani | 骨架屏与空/错状态、键盘可聚焦行与 `aria-*`、对比托盘反馈、`prefers-reduced-motion`、窄屏侧栏折叠 |
| **performance-optimization** | [addyo/agent-skills](https://github.com/addyo/agent-skills) · Addy Osmani | 先测排名查询基线（`PERF.md`）再改；物化位置分列 + SQL 分页；改后复测并抽查排名一致性 |

免安装成品仍只需解压后双击 `启动FM27球探.bat`，不额外安装依赖、不拉 CDN 字体或前端框架。
