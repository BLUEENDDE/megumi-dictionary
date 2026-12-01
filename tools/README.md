# tools

生成 `assets/` 里数据的脚本。跑之前先看这一页，比翻历史脚本快。

## 词族：families.json

```powershell
python tools\build_families.py --check   # 只统计：族数、规模分布、抽样 8 个族
python tools\build_families.py           # 写回 assets/families.json（先存 .bak）
```

- 来源：`assets/affixes.json`（词 → [词根, 词缀]）按词根分组，词根释义取 `dictionary.json`；
  旧 `families.json` 里校对过的词根释义优先保留，成员取并集。
- 规则：词根必须在词库里；剔除纯属格词缀（`-nya` / `-ku` / `-mu` 等）；一个族至少 2 个派生词。
- 现状（2026-11-30）：**3,584 族 / 12,330 个派生词**（重排前 1,124 族 / 4,290 条）。
- 拆解数据本身会错（`keairan` 记成词根 `airan`、`mengurus` 记成 `ngurus`），脚本里有针对性修补：
  后缀漏拆（`-an` / `-kan` 留在词根里）、`me-`/`pe-` 错拆、超短词根配单前缀的一律剔除。
- **联动**：词根释义直接取自词库，所以先用 `apply_gloss_overrides.py` 改好释义、再重跑本脚本，
  词族里那条释义就会跟着更新。

## 教材词库：《新编基础印尼语一（单词）》

```powershell
python scripts\build_db.py            # data_1~4.py → export/新编基础印尼语一（单词）-词汇数据库.xlsx
python tools\build_newbase1.py --check # 只统计：条数、课次分布、缺字段、重复词
python tools\build_newbase1.py         # 生成 assets/newbase1.json（App 读的那份）
```

- 词条真身在 `scripts/data_1.py`（A–D）、`data_2.py`、`data_3.py`、`data_4.py`（2026-11-29 补的 17 条漏词）。
- 每条是 `(词, 词性, 中文释义, 课次[int], 例句印尼语, 例句中文, 语法解释)`，一行一条。
- xlsx 是生成物，**别手改**——改了也会被下一次 `build_db.py` 覆盖。要改词就改 data 文件。
- 课次已按 13 页扫描件印刷体的括号数字重采过一遍（2026-11-29）；印刷体里跨多课的词条保留原值。
- 同一拼写出现在多条时（如 `dalam` 介词/名词），`build_newbase1.py` 会合并成一条，
  因为 App 的进度是按单词字符串作 key 的。

## 语法书：《新编基础印尼语二（语法）》

```powershell
python tools/import_grammar_book2.py --check   # 只统计、校验
python tools/import_grammar_book2.py           # 整体替换 book2，写回 assets/grammar.json（先备份 .bak）
```

- 输入：`docs/新编基础印尼语二-语法数据库.json`（`meta` + 四个分类表：介词 27 / 连词 24 / 词缀 18 / 语法归纳 17，共 86 条）。
- 输出：只替换 `grammar.json` 里 `book = 新编基础印尼语二（语法）` 的条目，另一本《新编印尼语（语法）》原样保留。
- 字段映射：`term → title`、`title → summary`、`explain + lesson → body`、`examples → examples`；新表不带练习，`practice` 留空。
- `RELINK` 表负责把 book1 里指向旧 book2 的 `related` 重定向到新 id（如 `b2-p005 → dengan-005`）。
- 改了 JSON 就重跑这个脚本，再 `flutter test`、`flutter build apk`。

> 旧的 `build_grammar_book2.py`（从 xlsx 生成）已被这个 JSON 直导取代，不再维护。

## 依赖

需要 `openpyxl`。这台机器上 DSH 自带的 Python 就有：

```powershell
C:\Users\1\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe tools\build_grammar_book2.py
```

## 注意

- 脚本会整段重写 `grammar.json`，但保留其它书；`id` 按表内顺序重新编号（`b2-s001` / `b2-m001` / `b2-p001` / `b2-v001` / `b2-d001`），所以**替换后旧的浏览历史会指向不存在的 id**——App 打开语法页时会自动把这些失效记录清掉。
- 词库、词族、词缀（`dictionary.json` / `families.json` / `affixes.json`）的生成脚本还没搬进来，仍散在 `D:\dev` 顶层。

## CHANGELOG

```powershell
python tools/gen_changelog.py   # 从 git log 重写 CHANGELOG.md，按日期倒序
```

发布说明放在 `docs/releases/v<版本>.md`，发 Release 时直接贴。

## 释义修正（dictionary.json）

完整词库不进仓库（本地 skip-worktree 挂着），所以逐条修正和删除都记在 `gloss_overrides.json`：

```powershell
# 评审表 → overrides（默认读「建议释义」列；修订表里若把新释义写在别的列，用 --gloss-column 指定）
python tools/apply_gloss_overrides.py --import-xlsx tools\source\词汇释义修订-20261126.xlsx
python tools/apply_gloss_overrides.py --import-xlsx tools\source\句子式释义修订-20261126.xlsx --gloss-column "当前释义"

# 对照原表，原表里有、修订表里没有的 → 标记删除
python tools/apply_gloss_overrides.py --delete-missing docs\句子式释义清单-20261126.xlsx

python tools/apply_gloss_overrides.py --check    # 只看会改什么
python tools/apply_gloss_overrides.py            # 应用：改释义 + 删词条
python tools/apply_gloss_overrides.py --restore  # 误删了？从 deleted_entries.json 放回去
```

- 表里「建议释义」为空跳过；写「删」的只统计不执行。
- `fixes` 里可带可选的 `ex` / `exc` 字段，会一并改写例句；传空串即清掉。
  OCR 常把邻条的例句粘到本条名下（例如 `negeri` 挂着「他表演瓶子内壁画的」），
  这种就写 `{"w": "...", "g": "...", "ex": "", "exc": ""}` 一次处理干净。
- 「无法确认 / 疑似 OCR 残缺，无法确定」这类批注统一写成 **无法确定**。
- 删掉的词条整条存进 `tools/deleted_entries.json`，随时可 `--restore`。
- 每条修正记 `w` / `g` / `why` / `old`，换了机器重装数据后跑一遍即可复原。
- 现状（2026-11-26）：无汉字释义 253 条已全部补齐；句子式释义 708 条里，121 条修订保留、587 条判为 OCR 例词/残词已删（词库 49,255 → 48,668）。
