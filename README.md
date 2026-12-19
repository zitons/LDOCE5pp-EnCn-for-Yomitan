# LDOCE5pp En-Cn → Yomitan

把《朗文当代高级英语辞典 5++（LDOCE5++ V2.15 En-Cn）》的 MDX/MDD 转成
[Yomitan](https://github.com/yomitan/yomitan) format-3 词典包。

## 下载词典

最新正式版为 [v2026.10.19](https://github.com/zitons/LDOCE5pp-EnCn-for-Yomitan/releases/tag/v2026.10.19)。

| 语言 | 标准排版 | 紧凑排版 |
|---|---|---|
| 英汉双解 | [下载](https://github.com/zitons/LDOCE5pp-EnCn-for-Yomitan/releases/download/v2026.10.19/LDOCE5pp_Yomitan_2026.10.19.zip) | [下载](https://github.com/zitons/LDOCE5pp-EnCn-for-Yomitan/releases/download/v2026.10.19/LDOCE5pp_Yomitan_2026.10.19_compact.zip) |
| 纯英文 | [下载](https://github.com/zitons/LDOCE5pp-EnCn-for-Yomitan/releases/download/v2026.10.19/LDOCE5pp_Yomitan_2026.10.19_EN.zip) | [下载](https://github.com/zitons/LDOCE5pp-EnCn-for-Yomitan/releases/download/v2026.10.19/LDOCE5pp_Yomitan_2026.10.19_compact_EN.zip) |

同一种语言的两个包使用相同的词条内容。紧凑版把例句译文放在同一行，收起的附加面板并排显示。

| | |
|---|---|
| 行数 | **245,933** = 64,659 条内容行（64,390 个不同词头，其中 269 个词头有两条内容行）+ 181,274 条别名重定向行（双语与纯英文同） |
| 语言 | 双语（英文释义 + 中文翻译/搭配中文）；纯英文版（`_EN`）零 CJK |
| 词头 | 音标（含英美差异与重音标记）、●●● 核心词等级（悬停提示）、S/W 频次徽标、词性、语法框、词形变化 |
| 词条内链接 | 1,949,979 条活链，**零悬挂**；4,875 条因源库缺目标而降级 |
| 词频标签 | 保留朗文 S1–S3、W1–W3 标签，不附带独立词频表 |
| 排版 | 主题自适应（跟随 Yomitan 的明暗主题，不跟操作系统） |
| **无样式表可用** | 义项用原生 `<ol><li>`、例句用嵌套 `<ul><li>` —— **Anki 制卡/纯 HTML 导出等没有样式表的环境下仍有列表层级与缩进**；编号和例句标记以内文保留，不依赖 CSS |

## 安装

Yomitan → `Dictionaries` → `Load zip` → 选下载到的 zip。

> ⚠️ **尚未做真机导入验收**（见下文「说明」）。所有验证是"结构合法 + 能被 Yomitan
> 真生成器渲染成 DOM"，不等于扩展 UI 内交互全部正确。

## 英语发音库（Hoshi Reader/Fushi）

当前版是 2026-11-18 的 **5 in 1 + ODE 2024** 发音库，本地文件为 `yomitan_audio/tld.db`。
实测有 **6 个音源、809,089 条录音、221,641 个词头**，文件约 3.05 GiB。该数据库只在本地交付，
请用自备源文件构建。

两款应用的导入入口、音源、构建步骤和验证方法见 [`AUDIO.md`](AUDIO.md)。

## 无 CSS 环境（Anki 制卡等）

导出的卡片若不带词典样式表，本包仍保有结构，这是**刻意设计**：义项是 `<ol><li>`、
例句是嵌套 `<ul><li>`，浏览器保留列表层级和默认缩进；编号使用词典自身的**源编号**，
例句标记以内文保留。两种模式都关闭 UA 自动编号，避免义项 `7、8、9、10` 被重编为 `1、2、3、4`。
色彩以行内样式兜底（中文绿、词性蓝、字段绿粗）。

加载样式表后，CSS 提供绿色编号芯片、例句伪元素和紧凑的悬挂缩进；无样式表时，源编号和
内嵌标记仍然可见。两种环境都有验证脚本：

```bash
python converter/regress_render_contract.py <package.zip>   # 真 Chrome 双模式
python converter/regress_inline_vs_css.py   <package.zip>   # 行内兜底与类规则等值
python converter/regress_list_validity.py   <package.zip>   # 列表嵌套合法（孤儿 li = 0）
```

## 仓库内容

本仓库维护**朗文 5++ 的 Yomitan 转换**与 **Hoshi Reader/Fushi 英语发音库**的源码、文档和验证脚本。
词典 ZIP 通过 GitHub Release 提供，原始词典文件和本地音频数据库由 Git 忽略。

## 重建

```bash
# 依赖：Python 3.11+、beautifulsoup4、lxml、tqdm、mdict-utils
python converter/ldoce2yomitan.py \
  -i "extract/LDOCE5++ V 2-15.mdx.txt" \
  -o yomitan_full -m bilingual --revision local

# 纯英文（源里 cn_txt 全剥；校验器强制全 bank 零 CJK）
python converter/ldoce2yomitan.py \
  -i "extract/LDOCE5++ V 2-15.mdx.txt" \
  -o yomitan_full -m mono --revision local
```

增加 `--css-variant compact` 可用紧凑排版。重建已发布的版本时，请使用对应的版本标签。
原始 `.mdx`、`.mdd` 和解包文本由本地提供。
自己准备时用 `mdict-utils` 解包 `.mdx`，并把 `LDOCE5pp_config.ini` 一类的
同目录文件放好。约 15 分钟一趟（单进程）。

调试构建（只渲染指定词、JSON 带缩进，便于目检）：

```bash
python converter/ldoce2yomitan.py -i "extract/LDOCE5++ V 2-15.mdx.txt" \
  -o yomitan_debug -m bilingual --test-words "improve,the,child" --keep-json
```

## 文档

| 文件 | 内容 |
|---|---|
| [`HANDOVER.md`](HANDOVER.md) | **接手先读这个**。项目全景、Yomitan format-3 契约速查、70 条踩坑清单（多数跳过必返工）、内容守恒验证方法、Hoshi 音频库附录 |
| [`REVIEW.md`](REVIEW.md) | 独立审查报告：D0–D41 + N1–N3 逐条缺陷、影响面量化、复现命令、已排除的怀疑 |
| [`AUDIO.md`](AUDIO.md) | **Hoshi Reader/Fushi 本地音频库**的使用、格式和重建 |
| [`docs/TYPOGRAPHY.md`](docs/TYPOGRAPHY.md) | 排版/CSS 层审查（T1–T8），含"原版 CSS 用不了"的原因 |
| [`docs/IMPROVEMENTS.md`](docs/IMPROVEMENTS.md) | 性能改进清单与实测数据 |
| [`README-yomitan.md`](README-yomitan.md) | 成品说明与审计链 |

## 本地工作区

| 目录 | 内容 |
|---|---|
| [`converter/`](converter/) | 朗文主转换器、音频构建和审计脚本 |
| [`docs/previews/`](docs/previews/) | 随仓库保存的参考截图 |
| `yomitan_full/` | 朗文 5++ 的构建输出 |
| `yomitan_audio/` | 本地发音数据库 |
| `_tmp/` | 本地测试和临时输入，也可能包含已注册的 Git worktree。先用 `git worktree list` 确认其位置 |

朗文原始 MDX/MDD 和解包目录 `extract/` 的用法见上面的重建步骤。

## 验证

审计脚本在 `converter/`，全部可独立复跑（**刻意不复用转换器自带的校验器**）：

| 脚本 | 作用 | 最近一次结果 |
|---|---|---|
| `audit2_schema.py` | 官方 JSON Schema（index / tag / term / **term_meta**） | term-bank 抽样 50,402 行 failures **0** |
| `audit3_reproduce.py` | 用对应版本的转换器对比抽中词头的所有正文及别名 | 有差异、无法重建或结构检查失败时退出非零 |
| `audit4_structure.py` | 独立结构扫描（seq、SC 契约、链接/重定向悬挂、CSS 覆盖） | 违规 `NONE`、悬挂 **0**、CSS `missing=[]` |
| `audit5_headword.py` | 词头污染门禁 | **0 (0.00%)** |
| `audit8_head_order.py` | 词头顺序 vs 源 DOM（逐 head 块配对） | 不一致 **0** / 数量不符 **0** |
| `audit9_text_conservation.py` | 逐词条文本守恒（找"悄悄丢内容"） | 缺口 1.74%，全部为有意取舍 |
| `regress_list_validity.py` | 列表嵌套合法（孤儿 `<li>`、列表内非法子节点） | 836,768 个 `<li>` **零孤儿** |
| `regress_head_separation.py` | 无 CSS 时芯片不得粘连（真 Chrome） | 样本 **0 粘连** |
| `regress_inline_vs_css.py` | 行内兜底在有 CSS 时必须是 no-op | 22 条声明全部等值 |
| `regress_render_contract.py` | 真 Chrome 渲染契约（主题色 / 源编号 / 标记） | **PASS** |
| `regress_review_followup.py` | 发布门禁与文本处理的 14 组单元回归 | **14/14 OK** |
| `regress_hanging_indent.py` | **D44 悬挂缩进**：静态禁负 `text-indent` + 真 Chrome 测编号列对齐 | 静态 **0 违规**；无 Chrome 时 SKIP（进套件 `SKIP_OK`） |
| `audit_2026_09_14/regress_new_findings.py` | 空记录门禁、词内接缝及正反例 | **14/14 OK** |
| `audit_2026_09_14/official_schema.mjs` | 实际 Yomitan AJV 全量校验 | 新双语/mono 全部 **491,866 行通过** |
| `audit_subsequence_loss.py` | 内容守恒：剥空白后旧文本须为新文本有序子序列 | **245,664 词条 0 损失** |
| `build_five1_audio2.py` / `build_ode_audio.py` | 从自备 MDX/MDD 构建两组音源 | 构建步骤见 [AUDIO.md](AUDIO.md) |
| `rebuild_compact.py` / `validate_audio_db.py` | 检查音源、SQLite 完整性和 Hoshi 查询 | 本地成品 6 个音源、0 条索引缺录音 |

### 发布前全量校验 Yomitan Schema

使用 Node.js 22 或更高版本，把 [Yomitan 官方扩展](https://github.com/yomidevs/yomitan/releases) 解压到仓库根目录的 `yomitan-ext/`，确保该目录直接包含 `manifest.json`、`lib/validate-schemas.js` 和 `lib/zip.js`。本地验证使用 26.8.24.0。校验离线运行，无需 npm 安装依赖。

在仓库根目录用 PowerShell 执行，按实际构建目录调整路径。

```powershell
python converter/audit_2026_09_14/test_official_schema.py
$zips = (Get-ChildItem yomitan_fixed/2026-10-20-group-column/*/*.zip).FullName
node converter/audit_2026_09_14/official_schema.mjs --output converter/audit_2026_09_14/results/official_all.json @zips
```

脚本调用扩展自带的 AJV 校验器检查每个包的 index、term 和 tag 全部 JSON。朗文成品还要求 format 3、不含 term_meta 分库、term 和 tag 分库均存在且非空、编号从 1 连续，并拒绝重复文件和未识别的 JSON。失败时退出码非零。报告记录扩展版本、校验器及词典包的 SHA-256 和各分库行数。省略 `--output` 时每包单独生成报告。

该检查独立于每次构建的内置校验。内置校验结果为 `rows=245933 dangling=0 seq_ok=1`，且
**渲染异常或空记录都会中止发布**（连 `--skip-validation` 也拦）。

## 目录

```
converter/                   转换器与全部审计脚本（唯一事实来源：ldoce2yomitan.py）
yomitan_full/                构建输出（入库的只有 index/styles/tag_bank；zip 见 Release）
yomitan_fixed/               各轮修复的验证包（按日期分目录）
yomitan_audio/               Hoshi Reader/Fushi 音频库输出（tld.db，本地文件）
mdd_assets/                  从 .mdd 取出的原版 LM5style.css 等（用于排版核对）
scgen_test/                  Node+jsdom 里跑 Yomitan 真 structured-content 生成器的测试台
```

## 说明

- 词典内容版权归 **Pearson Education Limited**。本仓库公开转换源码和文档，原始 MDX/MDD 由使用者自行准备。
- 已完成隔离 Chrome 中的实际 Yomitan 导入器/IndexedDB 全量导入；**完整扩展 UI、Anki 客户端仍未验收**，不把组件级验收等同于整个应用。
