# 性能说明

## 排名查询（SQLite）

旧写法用 CASE 把 NULL 排到后面，会强制 TEMP B-TREE，用不上 idx_players_can_* 部分索引。

现写法：
- 降序：ORDER BY score_xx DESC（SQLite 下 NULL 已在后）
- 升序：ORDER BY score_xx ASC NULLS LAST

中位数（limit=50，含 COUNT，真实存档约 8.3 万球员）：

| 位置 | 改前 CASE | 改后 | 约倍数 |
|------|-----------|------|--------|
| ALL  | ~47 ms    | ~11 ms | ~4× |
| GK   | ~110 ms   | ~0.6 ms | ~180× |
| CB   | ~108 ms   | ~0.9 ms | ~120× |
| FB   | ~111 ms   | ~1.0 ms | ~110× |
| DM   | ~112 ms   | ~1.1 ms | ~100× |
| AM   | ~114 ms   | ~1.3 ms | ~85× |
| ST   | ~110 ms   | ~0.9 ms | ~120× |

姓名/俱乐部模糊搜索仍是 LIKE 全表扫描，约数十毫秒级，未上 FTS。

翻页请求可带 include_total=false 跳过 COUNT；前端缓存已看页并预取下一页。

排名前三未变（例：ST Haaland 21.14 / Mbappé 19.07 / Højlund 19.02；CB Gadou 17.56 / Khusanov 17.4 / Saliba 17.28）。
