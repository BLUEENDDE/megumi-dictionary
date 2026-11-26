# megumi辞書

一个印尼语背词 App：单词四选一测验 + 间隔重复 + 词根关系网 + 语法库。

Flutter 写的 Android 应用，本地存储，不联网（只有「检查更新」会读 GitHub）。

## 功能

- **单词记忆**：一个词一个词地记，四选一选中文释义
- **间隔重复**：答对推进记忆格（1 / 2 / 4 / 7 / 15 / 30 天），答错打回重来
- **分级词单**：49,255 词分初级 2,500 / 中级 7,500 / 高级 39,255，另有教材词单与自建词库
- **词根关系网**：点单词右侧的图标，看同一词根派生出的词按词缀排列对比
- **语法书**：两本，按分类看规则、例句，看完直接做题
- **搜索**：词条与语法都能搜
- **数据备份**：导出 / 导入 JSON 备份

## 构建

```bash
flutter pub get
flutter build apk --release
```

需要 Flutter 3.35+、JDK 17、Android SDK 36。产物在 `build/app/outputs/flutter-apk/app-release.apk`。

## 数据

仓库里的 `assets/` 只放了**示例数据**，够把项目跑起来：

| 文件 | 仓库里 | 完整数据 |
| --- | --- | --- |
| `dictionary.json` | 40 条示例词 | 49,255 词（`w` 单词、`g` 释义、`lvl` 0 初 / 1 中 / 2 高、`p` 页码，18,065 条带 `pos`，8,516 条带例句 `ex` / `exc`） |
| `families.json` | 空数组 | 1,122 个词族 |
| `affixes.json` | 空数组 | 16,456 个可拆词的语素拆解 |
| `dictionary_raw.json.gz` | 51,120 条 OCR 原文 | 同左 |
| `newbase1.json` / `newbase2.json` | 教材词表 460 / 953 词 | 同左 |
| `grammar.json` | 两本语法书 193 条 | 同左 |

完整词库来自自行扫描的《印度尼西亚语汉语大词典》，OCR 后逐页解析，仅供个人学习使用；
它只在本机的开发副本里，用 `git update-index --skip-worktree` 挂着，所以 `git status` 看不到改动、也不会被误提交。

改单条释义别直接改 JSON：写进 `tools/gloss_overrides.json`，再跑 `python tools/apply_gloss_overrides.py`，
这样换机器、重装数据之后还能复原。


## 语法书

`grammar.json` 里按 `book` 分两本，界面上的书柜可切换：

- **《新编印尼语（语法）》** 44 条：人工整理 + Obsidian 笔记，分类为句子 / 句型 / 词缀 / 交际 / 词汇。
- **《新编基础印尼语二（语法）》** 149 条：来自 `tools/source/` 里的 xlsx，按 8 个分类组织（句型 20、连词与从句 27、词缀 22、介词 40、否定与时态 9、比较与程度 4、词汇与搭配 12、辨析 15），其中 39 条带练习（共 54 道）。

换一本、或者改 xlsx 之后，跑 `tools/build_grammar_book2.py` 重新生成；脚本只替换这一本书，其它书原样保留。

## 目录

```
lib/
  screens/     页面（背词、词族、语法、测验、设置）
  services/    数据层（词典、进度、设置、词族、语法、历史）
  widgets/     复用组件
  theme/       配色
assets/        词库与语法数据
tools/         数据生成脚本（语法书、更新日志）
docs/releases/ 各版本的发布说明
test/          单元与组件测试
```

## 测试

```bash
flutter test
```

## 说明

词库数据来自自行扫描的纸质词典，仅供个人学习使用。网页版在 `D:\dev\megumi-site`（另一个仓库），词库与 App 同步，但没有语法模块。
