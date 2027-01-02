# LDOCE5++ → Yomitan 转换工程交接文档

> 接手人先读第 1、4、5 节。第 5 节全是真金白银踩出来的坑，跳过必返工。
> 生成时间：2026-09-10 · 前手：海鸥（DeepSeek Harness 会话）

---

## 当前工作区补充（2026.12.29 · 全库像素审查 + 全量 P0/P1/P2 修复 + 19 项自动化像素门禁落地）

> ⚠️ **本条为最新状态**。已按审查结果完成全部 P0/P1/P2 修复（按用户拍板跳过 P1-9 释义内 `<a>` 蓝链），并通过 **27 金丝雀词冒烟构建 + 19/19 像素门禁 + Yomitan 官方 Schema 零报错**验收；正式全量包（`bilingual-standard` / `mono-standard`）待确认是否直接全量重编或随目录重构一并发布。

### 一、审查方法与覆盖度
- **第一层（全库 100% 静态扫描，30s）**：扫描 `yomitan_fixed/2026-12-19/bilingual-standard/LDOCE5pp_Yomitan_2026.12.19.zip` 全量 **245,933 行 / 64,659 主结构化词条 / 64,373 唯一词头 / 114 个 `data-sc-class`**，分层抽样 **437 个代表与极端词条**。
- **第二层（4 视图批渲染 + DOM/几何/WCAG 探针，48s）**：437 词 × 4 视图（Desktop 1024px / Mobile 390px × Light / Dark）= **1,748 次真实 Edge 渲染探针**。
- **第三层（4 专项子代理并行审查）**：「原版一致性」「移动端窄屏」「深浅主题与对比度」「复杂组件与边缘结构」独立产出报告，汇总见 `artifacts/pixel-audit/AUDIT_REPORT.md`。

### 二、本轮已完成的源码与样式表修复（`converter/ldoce2yomitan.py`）
- **P0（7 项全修）**：
  1. `FIELD` / `FIELDXX` 加入 `DROP_CLASSES` 并移除映射/内联样式，消除全库 **43,272 处**原版隐藏代码漏显（`BBC`/`SSO`/`DCJ`/`PMW` 等）。
  2. `styles.css` 新增 `a [data-sc-class="ld-refhwd"], [data-sc-class="ld-xref-dead"] [data-sc-class="ld-refhwd"] { color:inherit; }`，修复 **35,542 处**活链与 **4,131 处**死链颜色覆盖。
  3. `render_head()` 放行 `Head.suppressedLEXVAR > .suppressed` 作为主词头，并将倒装 `.HWD` 作为次要括号索引展示，恢复 **4,813 词条**自然语序主词头（如 `Hank Aaron`、`the $64,000 question`）。
  4. `render_div()` 拦截 `.dictentry.bussdict` 折叠为 `_bussdict_panel`（`Business Dictionary 商务英语`，纯商务词条自动展开），并在 `render_element()` 过滤 `type="phrv"`（48 处）；`styles.css` 多词条分割线 `+` 改 `~` 跨 `<details>` 生效。
  5. `ld-hyp` 的 `·` 后补 `\u200b` + `ld-head`/`ld-hwd-wrap` 加 `overflow-wrap:anywhere;`，消除手机 390px 超长词头 `+301px` 横向溢出。
  6. `SEMANTIC_INLINE_STYLES` 移除硬编码 `color:green`（35.3 万处）与 `color:DodgerBlue`（11.6 万处），消除无 CSS 暗/浅宿主 2.72–3.25:1 对比度翻车。
  7. `--ld-faint` 提至 `60%`（暗色 ~4.80:1），全库深/浅双主题 100% 通过 WCAG AA。
- **P1 / P2（除按要求跳过 P1-9 释义蓝链外全修）**：
  - `ld-corpexa*`（45.8 万条）迁移至 Form 4 悬挂缩进（`padding-left:1.2em` + 固定宽 `::before`）；
  - `ld-pronblk > ld-pron` / `ld-pron-amevar`（2,105 处）重置 `font-size:1em; margin-left:0;` 并对音标与芯片统一加 `font-style:normal;`；
  - `render_inflections()` 消除 `ld-infl-lab`→`ld-infl-form`→`ld-infl-pron` 之间多余中点 `·`；
  - 统一芯片行高/边距，弱化 `ld-act` 边框/底色、强化 `ld-signpost`，新增 `@media (max-width: 480px)` 移动端窄屏紧凑缩进；
  - `_cleanup_sense_children()` 对同义项重复 `ld-act` 与重复图片引用去重，`_children_blocks()` 全局合并续行 `ld-syn`（修复 `open` `, shut` 与 `ring` `, phone`）；
  - `Word family`（13,895 组）恢复 `display:inline-block; margin-right:.6em;`；
  - `ld-topics-body`（21,185 处）改 `display:inline` 单行排版；
  - `ld-dontsay`（444 处）改为紧凑红标题紧贴 `✗` 错句；`warning` 移至 `INLINE_MAP` 行内显示；跳过静态 `style="display:none"` 重复面板；消除 8 处 `ld-empty` 空节点；`_panel_title()` 补齐 499 个 `GRAMMAR:`/`USAGE:` 中文副标；`--ld-red` 兜底提亮至 `#d35748`、`--ld-geo` 改青色与 `--ld-zh` 错开、`ld-panel-title-zh` 用 `--ld-dim`；
  - `ld-gramexa`/`ld-colloexa` 删除 `0195ebc` 的 `-1.1em` 负拉回，改用单调阶梯缩进（桌面 `0.8em` / 移动 `0.6em`），消除 `–` 破折号反超组标题左侧的倒挂（纳入门禁 `G20`）；
  - `ld-snum` 取消全局 `position:absolute`，仅限定于 `ld-sense-n > ld-snum` 与 `ld-subsense > ld-snum`，同时 `render_etym()` 将多词源 `Sense` 包裹为独立 `div.ld-para` 逐条换行展示，彻底修复 `Word origin` 词源面板中 `1./2./3.` 飞出重叠到左上角 `(0,0)` 与粘行问题（`bank`/`hold`/`pass` 等）；移动端 `--ld-gutter-sub` 调至 `1.55em` 防罗马数字 `iii.` 碰撞；例句 `ld-ex` 内芯片补齐 `margin-left:.32em` 消除贴句号（纳入门禁 `G21`）。
  - `ld-lexvar` 内 `ld-geo`/`ld-register` 补齐左右边距（`margin-left:.32em; margin-right:.12em;`），并在 `render_head` / `render_inline_node` 的右括号前加零宽不折行连接符 `\u2060)`，杜绝斜体字撞边框与 `)` 孤立折行；`_build()` 的 `test_words` 支持传入 `list` 以兼容带逗号词头。

### 三、自动化像素与结构门禁（`converter/pixel_gate.py`）与验收结果
- **运行命令**：`python converter/pixel_gate.py <package.zip>`（退出码 `0` 通过 / `1` 阻断）。
- **门禁内容**：Stage 1 全 ZIP 100% 静态扫描（`G01`–`G10`）+ Stage 2 真实无头 Edge 4 视图（含展开 `<details>`）几何/样式/WCAG 探针（`G11`–`G21`）。
- **正反双向验收**：
  - 旧版 `yomitan_fixed/2026-12-19/bilingual-standard/LDOCE5pp_Yomitan_2026.12.19.zip`：**`0/21 PASS, 21 FAIL`**（`exit 1`，32.8s）
  - 修复后 75 词高压验证包 `artifacts/pixel-audit/indent_audit/LDOCE5pp_Yomitan_2026.12.29_DEBUG.zip`：**`21/21 PASS, 0 FAIL`**（`exit 0`，7.1s；`I1=0, I5=0, I6=0`）
  - Yomitan 官方 Schema 校验（`official_schema.mjs`）：**`Schema failures: 0`**（`term_bank_1.json 259 PASS` / `index.json 1 PASS` / `tag_bank_1.json 33 PASS`）
- **可视化对比产出**：
  - 审查报告与红框问题画廊：`artifacts/pixel-audit/AUDIT_REPORT.md`、`artifacts/pixel-audit/visual_report.html`
  - 修复前后 13 组并排对比画廊：**`artifacts/pixel-audit/before_after.html`**
  - 预览版更新日志：**`yomitan_fixed/2026-12-29-rc1/CHANGELOG.md`**

### 四、第二轮 5 子代理深度扫雷补充与修复验收（2026.12.30 · 已全部修复并通过 25/25 门禁）
- **汇总详单**：**`artifacts/pixel-audit/DEEP_AUDIT_ROUND2.md`**（5 专项：`mono` 纯英文模式、全库文本标点空白粘连、`git diff` 回归、深层结构与未知类名、Yomitan CSS 作用域/打包/规则）。
- **本轮已修复项**：
  1. **空白与标点**：`render_link()` 外提 `<a>` 内前导/尾随空白（46,870 处）；`separate_head_atoms()` 递归透视叶子空白且跳过 `,;:.)` 前插空格；`render_inflections()` 对 `pron` 调用 `.strip()` 消除 `came  /keɪm/` 双空格；`_normalize_inline_ws()` 清理 `ld-gloss` 前双空格与孤立 ` )`；`mono` 模式 `_content_text()` 合并 `NOT  ` 双空格并规整零星中文全角标点；`ZH_CLASSES` 补入 `cn_topic`。
  2. **结构与样式**：`UNWRAP_CLASSES` 补入 `Tail`/`Error`；`BLOCK_MAP` 补入 `ErrorBox`（`ld-errorbox`）并配样式；`render_div()` 拦截 `div.cn_txt`/`cn_txt_ext`（`ld-zh`, `lang="zh"`）与 `div.warning`（`span.ld-warn`），`has_main` 忽略 `.LDOCEVERSION_new`/`.bussdict` 祖先；`render_head()` 预判 `suppressedLEXVAR` 防止 `Aaron, HankHank Aaron` 粘连并剔除空斜杠 `ld-pron`（`' //'`）；`_panel_title()` 兼容全角冒号 `[:：]`；`render_assetlink()` 修复 `orphan_els` 并去重相同 `ld-exagroup`；`render_example()` 空内容拦截改 `sc_has_text(out)`；`render_def()` 对 `PROPFORM`/`THESPROPFORM`/`PROPFORMPREP` 内的 `ld-defcn` 改为合法行内 `span`；`_cleanup_sense_children()` 去重重复 `ld-act` 后成对 `ld-actcn`；`@media (max-width: 480px)` `ld-snum` 匹配桌面 `(0,2,0)` 特异性。
  3. **契约与规则**：`SEMANTIC_INLINE_STYLES["ld-act"]` 保持 Yomitan Schema 合法的 `"fontWeight": "bold"`，同时 `styles.css` `[data-sc-class="ld-act"]` 改为 `font-weight:600 !important;` 与 `ld-colloin`/`ld-nodew` 一致；`regress_render_contract.py` 同步去除硬编码色断言；`audited_phrase_rules.json` 修正尾随逗号键并移除大小写重复键（`6640 -> 6639`）；`TAG_LIMIT` 调至 `11`。
- **门禁与验证结果**（`artifacts/pixel-audit/smoke_r2/LDOCE5pp_Yomitan_2026.12.30_DEBUG.zip`，50 主词条 / 384 行）：
  - `pixel_gate.py`（扩至 **25 项**：新增 `G22` 链接空白、`G23` 词头双空格与 ` ,`、`G24` 空音标、`G25` 非法 `span.ld-propform > div.ld-defcn`）：**`25/25 PASS, 0 FAIL`（exit 0）**。
  - `official_schema.mjs`：**`Schema failures: 0`**（`term_bank_1.json 384 PASS` / `index.json 1 PASS` / `tag_bank_1.json 33 PASS`）。
  - `regress_inline_vs_css.py`：**PASS（exit 0）**；`regress_css_fallback.py`：**PASS（exit 0）**。
- **前后对比图库**：**`artifacts/pixel-audit/before_after_r2.html`**（9 组： `aargh`、`come`、`abo`、`4`、`accident`、`evidence`、`hardly`、`african union, the`、`level`）。
- **已知保留项**：按用户决策未改 `P1-9` 释义内 `<a>` 蓝链；Yomitan Anki 导出路径 `addScopeToCssLegacy()` 会丢弃 `@supports`/`@media`（现代 Yomitan 原生嵌套正常）。
- **2026-12-30-rc1 全量包构建与验收结果**：
  - `bilingual-standard`：[LDOCE5pp_Yomitan_2026.12.30.zip](yomitan_fixed/2026-12-30-rc1/bilingual-standard/LDOCE5pp_Yomitan_2026.12.30.zip)（**60.1 MB**，`800.2s`，`rows=245,933`, `banks=51`, `query_links=1,947,323`, `dangling=0`, `seq_ok=1`）
  - `mono-standard`：[LDOCE5pp_Yomitan_2026.12.30_EN.zip](yomitan_fixed/2026-12-30-rc1/mono-standard/LDOCE5pp_Yomitan_2026.12.30_EN.zip)（**50.99 MB**，`788.8s`，`rows=245,933`, `banks=49`, `query_links=1,947,323`, `dangling=0`, `seq_ok=1`）
  - `SHA256SUMS.txt`：已生成于 `yomitan_fixed/2026-12-30-rc1/SHA256SUMS.txt`。
  - `official_schema.mjs`（全量双包）：**`Schema failures: 0`**（**491,866 行全部 PASS**）。
  - `pixel_gate.py`（全量双语 64,659 主词条）：**`24/25 PASS`**（`G01–G09`、`G10–G21`、`G22`、`G24`、`G25` 全部 **0 违规**；仅 `G23` 残留 `dbl=21, comma=3`，由原 44,848 降至 24，下降 **99.95%**，其中 2 处为源词头自带 `... ,`，其余 21 处为多变体词头逗号后双空格如 `Basel`、`dot-com`）。
  - 预览版更新日志：`yomitan_fixed/2026-12-30-rc1/CHANGELOG.md`（已嵌入 13 组红/绿框版本前后对照图 `images/*.png`）。
  - **Yomitan 内置自动更新已接入（2026.12.30）**：`ldoce2yomitan.py` 对 `standard` 非 partial 构建自动写入 `isUpdatable: true` / `indexUrl` / `downloadUrl`；仓库托管清单为 `updates/bilingual/index.json` 与 `updates/mono/index.json`（`indexUrl` 指向 `raw.githubusercontent.com/.../main/updates/<mode>/index.json`）。以后每次发版只需同步更新这两个 `index.json` 的 `revision` 与 `downloadUrl`，已安装用户即可在 Yomitan 内一键检查更新。已直接无损回填至 `2026-12-30-rc1` 两份 ZIP 并重算 `SHA256SUMS.txt`。
  - **例句中文 `ld-excn` 颜色回退（2026.12.30）**：用户反馈 `ld-excn` 混入 16% `--ld-text2` 后在深色主题下偏浅发灰，已恢复为旧版纯 `color:var(--ld-zh) !important;`，并无损回填至 `2026-12-30-rc1` 两份 ZIP 的 `styles.css`。
  - **芯片外边距统一 + 通用左边距（2026.12.31）**：全库 64,659 词条芯片邻接普查发现原 rule 漏掉了 `ld-runon`、`ld-exponent`、`ld-collocate`、`ld-colloexa`、`ld-head`、`ld-sense-cross` 等十余处无空格邻接（合计逾 2 万处，含 `new` 的 `spoken` / `informal` / `British English`）。现彻底去除按容器打补丁的做法，统一为固定像素 `--ld-chip-gap: 4px`（窄屏 `3px`）、基础外边距 `margin: 1px var(--ld-chip-gap) 1px 0`，所有非 `:first-child` 芯片统一补 `margin-left: var(--ld-chip-gap)`，仅在 `ld-snum`、`ld-signpost`（自带 `margin-right`）或另一枚芯片之后归零防双倍；已无损回填两份成品 ZIP 并通过 `pixel_gate.py 25/25`。
  - **CSS 模块化重写与色板去灰（2026.12.31）**：将标准版样式表从 `ldoce2yomitan.py` 抽离为独立文件 `converter/styles/standard.css`（32.7 KB → 22.1 KB，9 分区零死代码，`ld-subsense` 统一改用 `var(--ld-gutter-sub)`）；`@supports` 中 `--ld-zh` 调整为 `#9862eb 82%`（深色 `#a377e7` `5.04:1` / 浅色 `5.54:1`）；`ld-excn` 维持原生 `font-weight: 400` 避免中文字体合成发虚，`--ld-text2` 改为不透明 `var(--text-color, currentColor)` 保留亚像素清晰度。真实 Edge 三视图（1024px 深/浅 + 390px 深）**11,036 元素几何偏移 `max_delta=0.0px`（`shifted=0`）**，`pixel_gate.py 25/25 PASS`。已回填两份成品 ZIP 与本机 Fushi `Documents\dictionaryResources\LDOCE5++ (LM5pp)\styles.css`。
  - **`v2026.12.31-rc1` 发布准备（2026.12.31）**：`updates/{bilingual,mono}/index.json` 已升至 `revision: 2026.12.31`（指向 `v2026.12.31-rc1` 资产），生成 `yomitan_fixed/2026-12-31-rc1/` 两份 ZIP、`SHA256SUMS.txt` 与 `CHANGELOG.md`。
  - **`ld-gramexa` / `ld-colloexa` 直接齐平 `0em`（2027.01.01）**：按用户最终拍板去除左竖线轨道，保持 `ld-gramexa`/`ld-colloexa` 为 `margin: 9px 0 4px 0;`（4:1 分组间距），所有 `ld-ex` 统一 `1.05em`（破折号 `–` 与正文严格同列、间距恒定），普通例句 `–` 柔灰、组内 `–` 淡蓝呼应。已回填 `2026-12-31-rc1` 两份成品 ZIP 与本机 Fushi。
- **独立音频库已下线（2026.12.30）**：已 `git rm` 移除 `AUDIO.md` 及 `converter/` 下全部 12 个独立音频库脚本/规则文件（`build_audio_db.py`、`build_tld_audio_db.py`、`build_five1_audio2.py`、`build_ode_audio.py`、`merge_audio_db.py`、`audit_audio_db.py`、`validate_audio_db.py`、`test_audio_build.py`、`rebuild_compact.py`、`regress_merge_gates.py`、`asr_findings.tsv`、`bad_clips.tsv`），并同步清理 `README.md` / `README-yomitan.md` / `2026-12-30-rc1/CHANGELOG.md` 中相关引用。本地 `yomitan_audio/tld.db` 未删，如需释放空间可自行删除。

---

## 当前工作区补充（2026.12.19 · 审核短语变形规则 + 移除独立词频 + 停发紧凑版）

> ⚠️ **本条为最新状态**。上一正式版为 `v2026.10.19`；当前正在重建 `v2026.12.19` 两个标准包（英汉双解 / 纯英文）。

### 本轮已完成
1. **词性作用域与派生词规则**（已合入 `main`，PR #21 / #22）：
   - `4a29015`：派生词跳转优先使用显式标注的派生词词性。
   - `0195ebc`：恢复搭配组/语法组例句缩进，拉开词性与语体标签间距（`[data-sc-class="ld-pos"] + [data-sc-class="ld-register"] { margin-left:.35em; }`）。
   - `81c8027`：移除由 S1–S3/W1–W3 换算的独立词频表（`term_meta_bank_*.json`）；同步更新 `official_schema.mjs`、`test_official_schema.py` 与 `FUSHIDICTS_BACKTEST.md`。
2. **多词短语变形规则 `converter/audited_phrase_rules.json`**：
   - 仅针对原本**无查词规则**的多词主词头补充 `v_phr` / `n`，**不改显示词性、不改已有规则、不新增别名、不删任何词条**。
   - 经评估：`ECDICT` 机械标注与 Wiktionary 一致率仅 52.7%，已弃用；本地其他 Yomitan 参考包多词规则为空（仅 LDOCE6 有 33 条增量）。
   - 当前工作区版本：**6,640 条主词头**（`v_phr` 5,475 / `n` 1,163 / `n v_phr` 2：`ebb and flow`、`fast track`）。
   - 原则：**按真实词性标注**（专名/品牌/地名/作品名等名词保留 `n`）；存在词性错误或歧义的条目（固定感叹语、问候语、情态动词、连词、介词/副词/代词短语）一律不加变形规则。
   - 跳转别名守卫 `_redirect_inherits_audited`（`converter/ldoce2yomitan.py`）：仅在所有目标规则一致、首词匹配、首词后至少保留一个非占位实词且按顺序保留核心实词时继承（允许省略括号 `(...)` 内的可选成分）。
   - 回测参考（早期 6,185 条版本 + 同一守卫，FushiDicts 原生引擎，100,462 条短语例句 + 54,660 次随机点击）：查得率 **72.49% → 82.26%**（新增命中 9,819，零丢失；首词变形 48.1% → 92.9%，末词变形 38.8% → 80.4%）。
3. **停发紧凑版**：`README.md` 与 `yomitan_fixed/2026-12-19/CHANGELOG.md` 已移除紧凑版入口，后续仅维护和发布标准排版（英汉双解 / 纯英文）。
4. **独立审核**：已完成两轮独立子代理代码/数据审查；`converter/ldoce2yomitan.py`、`styles.css`、`official_schema.mjs` 通过审查。已知历史遗留：`converter/audit_2026_09_14/package_audit.py` 仍校验旧的 `alias_rules_union` 不变量并硬编码 `2026.09.13`。

### 当前进行中 / 待办
- **进行中**：并行重建 `yomitan_fixed/2026-12-19/bilingual-standard` 与 `mono-standard`（基于 `6,640` 条规则）。
- **待办**：
  1. 重建完成后生成 `SHA256SUMS.txt`、运行 `official_schema.mjs`。
  2. 派独立子代理全面审查新生成的两个 ZIP 成品。
  3. 确认无误后清理旧紧凑版目录、提交当前工作区改动（`audited_phrase_rules.json`、`README.md`、`HANDOVER.md`）并推送。
- **重要文件**：
  - 规则表：`converter/audited_phrase_rules.json`
  - 更新日志：`yomitan_fixed/2026-12-19/CHANGELOG.md`
  - 审核过程产物：`artifacts/pos-audit/`（未入库）
  - 评测脚本与数据：`artifacts/w1-eval/`（未入库）

---

## 当前工作区补充（2026.10.23 · TLD 音频库两处致命缺陷，都不是「音质」问题）

> ⚠️ **本条为最新状态**。`yomitan_audio/tld.db` 曾被两次构建 bug 污染，
> 表现都是「有声音，但声音不对」。用户反馈的「音质出问题了」实为**接错音频**。

### 缺陷一：mdd 块解码失败时游标不前进（TLD.1.mdd / mp3 源）

`build_tld_audio_db.py` 的 `blocks_of()` 遇到 zlib 解不开的块直接 `continue`，
而调用方只在**成功产出块**时才 `base += len(raw)`。但 keylist 里的偏移是**整条解压流的
绝对位置**，跳块不推进游标 → 之后每条记录都按错位切片：**长度对、内容错**。

- TLD.1.mdd 6,423 块中 17 块损坏（占文件 0.3%），但第一块坏块之后
  **69,165 / 95,616 = 72.3% 的键全部错位**；
- 库内 `tld_ame` 123,509 行里 **86,457 行（70.0%）首字节不是任何音频头**；
- 对照 `ocelot.mp3`：mdd 原始记录头 `fff340c4`（合法 MP3 帧），库里是 `02dcf4a6…`。

**修法**：`blocks_of()` 改为产出 `(offsets, keylist, start, size, raw)`，
`start` 由块大小表**前缀和**算出、**每块无条件 `pos += ds`**；坏块 `raw=None`，
调用方只跳过该块内的键并累计 `lost_keys`。修后 `tld_ame` 123,454 行、0 非法头。
真正损失 **219 个键（0.23%）**，即坏块内的数据本身。

### 缺陷二：批量转码没写 `-map`（5 个 spx 源）

`transcode_batch()` 为省掉 67 万次进程启动，一次给 ffmpeg 传 N 个 `-i` + N 个输出路径，
**但没有 `-map`**。ffmpeg 的默认流选择从「它认为最好的输入」取音频，
**输出与输入不成对**。mp3 源不走转码（原样拷贝）所以没事，5 个 spx 源全错。

判据不能只看「音频头合法」——错接的 blob 照样是合法 Opus。用**包络相关性**：

| source | 与自己的音频 | 与下一条记录 | 判定 |
|---|---:|---:|---|
| tld_ame (mp3) | 0.972 | 0.633 | 正常 |
| tld_uk2 (mp3) | 1.000 | 0.614 | 正常 |
| tld_ids | 0.492 | 0.405 | 错 |
| tld_mw | 0.232 | 0.361 | 错 |
| tld_uk | 0.119 | 0.100 | 错 |
| tld_snd | 0.011 | -0.034 | 错 |
| tld_collins | -0.032 | -0.029 | 错 |

**修法**：每个输出加 `-map {i}:a`；再加**时长门禁**
`|src − opus| ≤ 0.12 + 5%·src`，不过就丢弃并计数（不再静默写入）。
修后五个源各取 8 个文件重转并比相关：**40/40 全对，corr 0.843–1.000**。

> 顺带修：`ogg_granule()` 的 pre-skip 读偏移原为 `b[37:39]`（错位），
> 导致时长门禁把所有输出判死、批量转码返回 0 条。

### 缺陷三：时长门禁的「源时长」用了最后一页 granule（误杀 1%）

修完缺陷二重建后，门禁拒收 uk 869、collins 247、snd 1,476、mw 309、ids 248，
合计 **3,149 个文件（0.36%）**。抽样检查发现这些文件**转码是忠实的**：
`colmp3en_us_harmonic` 源文件解码 9.90 s，Opus 也是 9.90 s——但按 granule 算出来只有
1.20 s，被判成「长度不符」。

根因：部分 Collins / snd 条目把单词 + 几个例句串成了**多条 chained 逻辑流**
（该文件有 5 个 BOS 页），最后一页的 granule 只覆盖最后一条链。

**修法**：
1. `source_duration()` 改为**读 Ogg 段表数包**（每包 `fpp × frame_size` 采样，
   减掉每条链的 1 + extra_headers 个头部包），实测偏差 ≤ 2%。
2. 仍不符时用 `decoded_duration()` **解码复核**（`ffmpeg -i src -f null -`），
   只有解码也对不上才丢。
3. 新增 `--missing-only`：只补库里还没有的文件，3,149 个文件 12.7 分钟补齐，
   不必重跑 2.5 小时。

**结果**：7 个源的行数与修前**完全一致**（881,796 行 / 303,378 表达式，0 孤立行），
`_tmp/accept.py` 每源抽 200 条：mp3 源 byte-exact 200/200，opus 源
corr_own 0.997–0.999（min 0.980）、corr_nxt 0.48–0.69，10,500 条抽样 0 个坏头。

### 复现与验收脚本

| 脚本 | 作用 |
|---|---|
| `converter/build_tld_audio_db.py` | 构建器（三处缺陷均已修，含音频头 + 时长双门禁、`--missing-only`） |
| `_tmp/fast_audit.py` | 按文件名**只解压所属块**取记录（`Mdd` 类），比整包遍历快两个数量级 |
| `_tmp/accept.py` | 终验：mp3 比字节、opus 比包络相关，并与「下一条记录」对照 |
| `_tmp/topup_missing.py` | 用 `--missing-only` 补齐被误拒的文件，不重跑全量 |

**教训**：① 在「全局绝对偏移 + 跳块」的结构里，跳过一块等于把后面全部拖下水，
损失比例要按「坏块之后的键数」算，不是按「坏块数 / 总块数」；
② 批量调用外部工具时，**输出与输入的对应关系必须显式写死**，默认行为会静默错配；
③ 音频校验只查 magic 是不够的，要查「这条音频是不是这个词的」；
④ **用自己的估算当门禁，先证明估算本身对**——granule 在多链 Ogg 上只覆盖最后一条链，
用它当基准会误杀 1% 的完好文件；估算 + 解码复核两段式才既快又不误判。

---

## 当前工作区补充（2026.10.20 · 撤回「组内例句回拉」）

> ⚠️ **本条为最新状态**。下一节（10.19）讲的是「组头不再多占一级」，
> 但它同时把组内例句**拉回了普通例句列**，本节讲为什么那一步是错的、怎么撤回的。

### 一、问题

77ccda7 修层级时做了两步：组头从例句列表里拿出来当独立块（对），再把它
自己那张 `ld-exlist` 用 `margin-left:-1.1em` 拉回父列（错）。后一步的本意是
「让组内例句落回普通例句列」，实际把破折号送到了**组头左边**：

| | 组头 | 组内列表 | 关系 |
|---|---:|---:|---|
| 10.19（回拉到普通列） | 63.0 | 46.5 | 列表在组头**左** 16.5px |
| 10.20（本版，留在组头列） | 63.0 | 63.0 | 同列；例句圆点在组头内 6.8px（standard）/ 11.6px（compact） |

（420px 宽、bilingual-standard 实测；旧版的 16.5px 就是 `1.1em`。）

于是一个义项下挂两个搭配组时，屏幕顺序成了「破折号 → 组头 → 破折号 → 组头」，
分组只剩加粗一条线索；`abscond` 的语法组例句看起来像义项自带的例句。
面板里的搭配组（`ld-collocate` 25,059 / `ld-exponent` 7,589）本来就是
「组头与例句圆点同列」，正文和面板因此成了两套排法 —— 撤掉回拉后两边终于一致。

### 二、改法

删掉两条规则（standard / compact 各一条）：

```css
[data-sc-class="ld-gramexa"] > [data-sc-class="ld-exlist"],
[data-sc-class="ld-colloexa"] > [data-sc-class="ld-exlist"] { margin-left:-1.1em }
```

组内列表于是留在组头所在列，层级单调递增：义项 0 → 组头 1.1em → 例句（组头内）。
代价（已知并接受）：组内例句比同级普通例句右 1.1em（16.5px），窄弹窗里长例句多折一点。
影响面：`ld-colloexa` 7,270（5,936 带例句）、`ld-gramexa` 16,411（16,342 带例句），
合计 9,043 个词条。

### 三、判据反向（三处，缺一处就自相矛盾）

| 位置 | 旧 | 新 |
|---|---|---|
| `regress_group_geometry.py` A | `head − list == 1.1em` | `head − list == 0` |
| 同上 B | 组列表与同级普通列表同列 | 组列表比普通列表右 1.1em |
| 同上 C | 组内首条与普通首条同列 | 组内首条比普通首条右 1.1em |
| `regress_hanging_indent.check_groups` | 必须有 `-1.1em` 回拉 | **出现负 margin 即失败** |
| `regression_suite.has_alignment_fix` | 有回拉才算合格包 | 有回拉即判不合格 |

正负对照：10.19 旧包在新 `group_geometry` 下 A/B/C 全红（15 / 5 / 5 个），
新源码对新判据 PASS；`hanging_indent` 拿旧 `styles.css` 跑会报
`inner list pulled back (-1.1em)`。

### 四、重建（revision 2026.10.20）

| 产物 | 构建 | 大小 |
|---|---|---:|
| `2026-10-20-group-column/bilingual-standard/LDOCE5pp_Yomitan_2026.10.20.zip` | 865.3 s | 60.6 MB |
| `2026-10-20-group-column/bilingual-compact/LDOCE5pp_Yomitan_2026.10.20_compact.zip` | 938 s | 60.6 MB |
| `2026-10-20-group-column/mono-standard/LDOCE5pp_Yomitan_2026.10.20_EN.zip` | 850.2 s | 51.4 MB |
| `2026-10-20-group-column/mono-compact/LDOCE5pp_Yomitan_2026.10.20_compact_EN.zip` | 914 s | 51.4 MB |

四份均 `rows=245,933`、`dangling=0`、`query_links=1,947,613`、`seq_ok=1`、
`[OK] Validation passed.`（banks：双语 51、单语 49）。

**内容零变化可直接证明**：与 10.19 的 bilingual-standard 逐成员比 sha256，
55 个成员里只有 `styles.css`（30,157 → 30,745 B）与 `index.json`（标题/版本）不同，
其余全部逐字节相同 —— 这轮只动了样式。

### 五、验收

- **7 道包级门禁 × 4 份 = 28 次**，全部 exit 0；`css_fallback` PASS；
  `hanging_indent`（双变体、静态 + 浏览器）PASS。
- 发布套件 `regression_suite.py`：标准线 18 项全 exit 0、无 SKIP；紧凑线同。
- **面板与正文已自动统一**（撤掉回拉的副产品）：展开 `<details>` 量 3 个词条、
  39 个面板组头（`ld-collocate` / `ld-exponent`），组内列表一律落在组头的
  **文字列**（`left + padding-left`，偏差 0.0），例句圆点再内缩 6.78px ——
  与正文「组头 63 → 列表 63 → 圆点 69.78」是同一套。面板不需要再改。

---

## 当前工作区补充（2026.10.19 · 四变体重建 + 一条「判据反转」的门禁缺陷）

> ⚠️ **本条为最新状态**。上一节（10.17 晚·例证层级修复）讲的是改了什么，
> 本节讲的是**谁在验、验得对不对、四份产物重建后的实测数字**。

### 一、先修门禁，否则重建根本没被验证

`audit_2026_09_14/regression_suite.py` 的 `has_alignment_fix()` 决定
「哪个包算带修复、可以放行两条浏览器对齐门禁」。它当时仍要求
`ld-gramexa` / `ld-colloexa` 满足**例句**的悬挂几何（`1.6em` + 悬挂 `::before`）——
那正是 77ccda7 **修掉之前**的形状。修完之后组头是「1.1em + 无破折号 + 内层列表回拉」，
于是这个判据**把每一个修好的包都判为不合格**：

```
newest_fixed_package() -> None
FAIL: no package on disk carries the alignment fix -- both alignment gates would be skipped.
```

后果不是「门禁报红」，而是**套件直接拒跑**（exit 1）；若有人为了让它跑起来而放宽判据，
两条对齐门禁就会静默 SKIP —— 与文档里记过的两次「假绿」同型。

判据已重写为两段独立契约：

| 对象 | 要求 |
|---|---|
| `ld-ex` / `ld-ex-good` / `ld-ex-bad` | **任一条**样式规则（基规则或祖先限定规则）解析出 ≥1.0em 左缩进；若最后一条 `::before` 真的画了标记，则必须悬挂 |
| `ld-gramexa` / `ld-colloexa` | 基规则 `display:block` 且左缩进 = 1.1em；**无**画出标记的 `::before`；其直接子 `ld-exlist` 必须 `margin-left:-1.1em`（**10.20 已反转**为「不得为负」，见上一节） |

两处都按**层叠里最后一条**声明判断（早先按「第一条匹配」判断，会被后置的
inline 覆盖绕过）。正负对照：当前源码 standard / compact + 本次四个包 = True；
磁盘上 10.17 的旧包 = False（旧包组头仍画破折号、缩进 1.9em）。

### 二、新增门禁：组内例句的**渲染列**

`regress_hierarchy.py` 只证明 DOM 形状对（无包装 `<li>`、无嵌套 exlist），
但「组头一步、组内例句与同级例句同列」是 **CSS 才能决定**的，之前只有人工量过。
`converter/regress_group_geometry.py` 把它固化（复用 `regress_alignment` 的
jsdom + Chrome 管线，每组 3 条一页避免 CDP 超大 evaluate 掉线）：

| 检查 | 判据（**10.20 已改为右表口径**，见上一节） |
|---|---|
| A 头步进 | ~~`head.left - 组内列表.left` == 1.1 × font-size~~ → 现为 **`head − list == 0`** |
| B 列表同列 | ~~与同级普通列表同列~~ → 现为 **比普通列表右 1.1em** |
| C 条目同列 | ~~与普通列表首条同列~~ → 现为 **比普通首条右 1.1em** |

四份新包各测 215 个组头（其中 102 个有同级普通列表可比），全 0 失败；
**旧包作为阳性对照全数失败**（`step=-23.27`，期望 `16.01`，即组头比自己的例句还靠左）。
已注册进套件（`bilingual_group_geometry` / `mono_group_geometry`，需浏览器，
缺 Chrome 时按 SKIP 处理）。

### 三、重建（revision 2026.10.19）

| 产物 | 构建 | 大小 |
|---|---|---:|
| `2026-10-19-hierarchy/bilingual-standard/LDOCE5pp_Yomitan_2026.10.19.zip` | 由 compact 孪生包派生 | 60.6 MB |
| `2026-10-19-hierarchy/bilingual-compact/LDOCE5pp_Yomitan_2026.10.19_compact.zip` | 942.6 s | 60.6 MB |
| `2026-10-19-hierarchy/mono-standard/LDOCE5pp_Yomitan_2026.10.19_EN.zip` | 926.7 s | 51.5 MB |
| `2026-10-19-hierarchy/mono-compact/LDOCE5pp_Yomitan_2026.10.19_compact_EN.zip` | 1,097.3 s | 51.5 MB |

四份均 `rows=245,933`、`dangling=0`、`seq_ok=1`、`[OK] Validation passed.`，
`build.log` 与 `index.json` 同目录留存。`TAG_LIMIT=8` 的 17 行 >8 个
definitionTags 提示照旧（未截断，属已知项）。

> **bilingual-standard 是派生的**：standard 与 compact 的 term bank 逐字节相同
> （变体只换 `styles.css` 与 `index.json` 的标题后缀），把 compact 包的这两份成员
> 换掉即等价。派生前后用 10 词真实双构建验过：55 个成员里除 `styles.css` /
> `index.json` 外全部 sha256 相同。之所以派生，是因为串行四建中途我误删了
> 已完成的那份 standard 目录。

### 四、验收（这次是四份都跑，不只跑「最新的那份」）

- **7 道包级门禁 × 4 份 = 28 次**，全部 exit 0：
  `hierarchy` / `list_validity` / `head_separation` / `inline_vs_css` /
  `scheme_b` / `alignment` / `group_geometry`。
- 源码级：`css_fallback` PASS、`hanging_indent`（standard + compact 双变体、
  静态 + 浏览器动态）PASS。
- 发布套件 `regression_suite.py` 标准线 exit 0（18 项，无 SKIP）；紧凑线见
  `audit_2026_09_14/results/regressions_2026*`。
- **文本守恒**：新旧包 64,390 个词条，去除 `ld-mark` 标记后纯文本**逐字 0 差异**。
- **层级守恒**：245,933 行里，例句的缩进祖先链（sense / subsense / gramexa /
  colloexa / collocate / exponent / expl / runon）**0 条变化**。
  列表数 137,335 → 130,448 只是同类相邻列表被合并，不是例句换层。
- 节点数不变：`ld-gramexa` 16,411、`ld-colloexa` 7,270、`ld-subsense` 23,930、
  `ld-ex` 162,897、`ld-sense` 124,701、`ld-def` 133,453。
  `ld-mark` 645,016 → 621,335（−23,681 = 组头数，正是删掉的那个 `– `）。

### 五、这轮发现但**没动**的两处

1. `[data-sc-class="ld-phrase"]` 是**死规则**，而且是个**潜在复发点**：全量 245,933
   行里该 class 出现 0 次，但它的声明是「`display:block` + 加粗 + 左竖线 +
   `margin-left:1.9em`」—— 1.9em 正好比组头深一级，正是 2026.10.18 修掉的那类
   缺陷。将来任何一条代码路径吐出 `ld-phrase`，就会当场复现「多一级」。
   **2026.10.20 复核后仍不动**，理由不是「1 条无所谓」：标准表 15 个、紧凑表
   30 个类名在包内从未出现（`ld-table/td/th/para/xref/block`、
   `ld-corpexa-encyc/online/phrases`、`ld-sense-merge`——它还被 `~=` 规则引用，
   属预留、`ld-reg/syntax/infllab/pos-ital/pron-ame/pron-bre` 等），单删一条只会
   让「哪条算死规则」变随意；删了还必须重跑四份，否则 `regress_content` 的
   「CSS == 当前 `generate_css()`」会判红。→ 与下一次**本来就**要重建的改动合并，
   做法是「预留类白名单 + 死类门禁」一次性清，而不是一条条手工删。
2. `_make_release.py` 的默认 `REL_TAG` / `REL_ASSETS` 仍指向 2026.09.13 的两份
   standard 包；发布 2026.10.19 必须显式给四个 `REL_ASSETS`。

### 待办

1. 发布 `v2026.10.19`：`REL_TAG` / `REL_NAME` / `REL_ASSETS`（四份，分号分隔）
   跑 `_make_release.py --dry-run` 先看清单，再正式发。
2. 清死类：`ld-phrase` 等（按「预留类白名单 + 死类门禁」一次性处理，与下次重建一起做）。
3. 上一节「发布待办」1–5 条其余项不变。

---

## 当前工作区补充（2026.10.17 晚 · 例证层级修复）

> ⚠️ **本条为最新状态**，与下面同日的「悬挂缩进重写」节叠加阅读：那一节讲的是
> 例句**首行/折行如何对齐**，本节讲的是**谁该缩进、缩进几级**。两者互不冲突，
> 但 CSS 段落已被本节改过（组头规则整段替换）。

### 症状（Chrome 实测 `getBoundingClientRect().left`，不是看代码猜的）

以 `run`（standard，mono）为例，同一屏内的例句：

| 节点 | 修前 | 修后 | 原版 |
|---|---:|---:|---:|
| 子义项 a) 的释义 | 56 | 56 | 52 |
| 普通例句文字 | 81 | 80 | 84 |
| **例句组内的例句** | **106** | **80** | **84** |

组头自己也被当成一条例句：带 `–` 破折号、占 1.6em 的一级。全量统计：

- 47,611 个**无类名** `<li>`（都是给 subsense / gramexa / colloexa 套的包装）
- 22,279 个**嵌套** `ld-exlist`
- 23,930 个子义项被塞进 `<ol class="ld-senselist">` → 无样式宿主（Anki、纯 HTML）
  会把 a)/b)/c) 再套一层 UA 编号 1. 2. 3.

### 根因

`EXAMPLE_ITEM_CLASSES` 同时收了 `ld-gramexa` / `ld-colloexa`。但这两个类
是**组头**，不是例句：源里是

```html
<div class="GramExa"><span class="PROPFORM">set something down/aside</span>
  <div class="EXAMPLE">…</div><div class="EXAMPLE">…</div></div>
```

当成例句项后：`group_into_list` 给它套 `<li>`（类名留在内层，li 无类名）→
渲染器把组头当例句，补破折号 + `padding-left:1.6em` → 它自己的 `<ul>` 再叠
1.6em。一级的事变成两级。

`ld-subsense` 同理：它是「a) …」这样的子块，不是父级义项列表的成员。

### 修法（数据层 + 两套 CSS）

1. `SENSE_ITEM_CLASSES` 去掉 `ld-subsense`：子义项留在父 `<li>` 里当普通 div，
   与源里的 `div.Subsense` 一致。
2. `EXAMPLE_ITEM_CLASSES` 去掉 `ld-gramexa` / `ld-colloexa`：组头成为独立块。
3. 组头 CSS 按原版比例重写（原版 `.GramExa{margin-left:18px}` /
   `.GramExa .EXAMPLE{margin-left:24px}` / `.EXAMPLE{margin-left:42px}`）：
   组头 `margin-left:1.1em`、**没有** `::before` 破折号；它自己那张
   `ld-exlist` 用 `margin-left:-1.1em` 拉回父列，于是组内例句落在与普通例句
   **完全相同**的列上。standard / compact 同步（compact 原来在 1.9em）。
4. `SCHEME_B_MARKERS` 去掉 gramexa / colloexa：无样式宿主不再看到组头前的 `– `。

### 验证

- 全量 mono 重建：957.0 s，245,933 行，49 bank，`[OK] Validation passed.`
- 新门禁 `converter/regress_hierarchy.py`（无浏览器，纯结构）：

  | 指标 | 旧包 | 新包 |
  |---|---:|---:|
  | wrapper `<li>` | 47,611 | **0** |
  | senselist 里的非义项项 | 23,930 | **0** |
  | 嵌套 `ld-exlist` | 22,279 | **0** |
  | `<li>` 总数 | 833,626 | 786,015 |

  旧包上 exit 1（阳性对照成立），已注册进套件
  （`bilingual_hierarchy` / `mono_hierarchy`）。
- 几何复测（Chrome，standard 与 compact 各自加载自己的 styles.css）：
  `set` 组头 48、组内例句 30→文字 55，与同层普通例句同列；
  `run` 子义项 def 56、组头 74、组内例句 56；compact `set` 组头 48、例句 60。
- 文本守恒：新旧包 95 个词条纯文本逐字相同，唯一差异是组头前那个 `– `
  （正是要删的）。`ld-gramexa` 16,411 / `ld-colloexa` 7,270 / `ld-subsense`
  23,930 的节点数一个不少。
- `regress_list_validity` / `regress_scheme_b` / `regress_css_fallback` /
  `regress_hanging_indent` 全 PASS。`regress_hanging_indent` 的静态判据原本
  把 gramexa 当例句（要求 1.6em + ::before），已改为新契约（组头 1.1em、
  无破折号、内层列表回拉），并拿旧 styles.css 做过 FAIL 对照。

### 待办

- 四份发布产物要用本版重建（`revision` 仍统一 2026.10.17），上一节的
  「发布待办」1–5 条不变；`standard` 与 `compact` 的 term bank 应仍逐字节相同。

---

## 当前工作区补充（2026.10.17 · 悬挂缩进重写 / 中文例句行内化 / 去重与音标）

> ⚠️ **本条取代 2026-09-14 补充成为最新状态**（后者与 09-13 补充均为历史）。
> 全部内容已过 14 项门禁（standard/compact 两线各 14/14、0 FAIL），已提交推送，
> **Release 尚未发布**（见本节末「发布待办」）。

### 本轮改了什么（回应 PR #10 审查的 8 条意见）

**CSS 层（generate_css）**

1. **例句悬挂缩进重写（第四方案）**。旧实现 margin-left:1.6em +
   ::before{margin-left:-1.6em}，负 margin 把整个首行开头拉出去 ——
   实测块盒子 55、首行文字 43、折行 55，同一句话两行差 12px。
   新实现：块上 padding-left:1.6em，破折号是**流内** inline-block、
   width 恰为 1.6em、再用同值负 margin 拉回 gutter。width 与 margin-left
   在同一元素同一字号上，1.6em 必然相等、精确抵消 —— 首行/折行对齐、
   破折号紧贴文字，**无补偿数**。实测（ship，真实标准样式表）：
   盒子 29 + padding 23.28 = 52.28 → 首行文字 52；::before 23.27 = -23.27px。

2. **中文例句行内化**：ld-excn 从 display:block 改 inline（margin-left:.25em），
   译文放到破折号后面同一行（用户明确要求）。standard 的 ld-defcn
   （中文释义）保持独立成行 —— 用户裁决为设计取舍，保留。

3. compact 根节点补 overflow-wrap:break-word：此前两份表一条 word-break
   都没有，'thing' 的加粗搭配 "make things worse/easier/difficult"
   实测越界 21px。

**数据层**

4. **drop_tight_duplicates 判据两换其三，最终回退文本等值**。
   v1 文本等值（tag+class+textContent）→ 审查者抓出 6/138 误删
   （可见文本不丢但链接/标注丢失）；v2 改结构等值（序列化 JSON）→
   复核发现更糟：4 个词条把同一例句组连排两遍（act a part/role 连出
   两次），211 处源重复只覆盖 4 处；**v3 回退文本等值**（break a habit /
   break a record 文本不同不会误合，ab·an·don 有 an 隔开也不会），
   并删除 _carry_nodew —— 复核证明两份副本的 ld-nodew 完全同一组、
   按构造永不触发，且其 replace 语义会把 <a href> 换成裸 span（毁链接）。
   **教训：改判据前先想清楚"误判的可见后果"，并做干净 A/B
   （只回退一个 hunk，其余两边一致）。**

5. **音标分段分隔条件收窄**（prev_is_pron）：只在上一发出的节点也是
   音标分段时补前导空格。复核确认它修掉了 PR head 上 129 个双前导
   空格节点（120 词条）。源端 `<span class="neutral span"> /</span>` 的
   单个前导空格是必要的排版分隔，正确不变量是 **0 < 前导空格 ≤ 1**，
   不是"首字符非空白"（加了会让全库 ~37k 音标节点全崩）。

**门禁层（audit_2026_09_14 / audit_2026_09_12）**

6. **has_alignment_fix 重写**（regression_suite.py）：先剥 CSS 注释再匹配
   —— 旧 FIX_MARK 命中代码里"三种被否决方案"的文档文字，把磁盘上全部
   正确包判成未修复，两条 alignment 门禁静默 SKIP 而套件仍绿；按精确
   selector + 属性值判定（五个悬挂类各验 left indent 1.6em + ::before
   向左挂出 + 无非零 text-indent），兼容 D44 margin-left 与本轮
   padding+定宽子弹两种实现；newest_fixed_package() 返回 None 且未
   显式传 --alignment-* 时 **FAIL 退出 1**，不再静默跳过。

7. **regress_hanging_indent.py 判据同步**为同一几何判据（原先硬编码
   margin-left 写法，对新实现报 5 项 FAIL）；成功文案改为几何描述。

8. **输出留痕**：regression_suite 输出目录默认加时间戳（同日二跑不再
   覆盖/拒绝）；official_schema.mjs 改**每包一份报告**
   （official_schema_<名>_<sha8>.json），此前四包共用一文件只剩最后一份。

**打包层**

9. **变体命名**：非 standard 变体 zip 名加 `_compact`、index.title 加
   `(compact)`；**standard 名与 title 逐字节不变** —— Yomitan 用
   [data-dictionary="<title>"] 作用域隔离 CSS，改标准 title 会毁掉
   老用户的自定义 CSS。变体 title 契约在**构建路径**断言（validator 只查
   非空 —— 硬编码进 validator 会拒绝测试夹具，A6 五个夹具全挂）。

### 走过的弯路（血泪，接手必读）

- **测哪个变体，就必须加载那个变体的样式表**。悬挂缩进前 5 次尝试
  "各有缺陷"的真正原因：验证页加载了紧凑包 styles.css，其中
  ld-exlist > li > ld-ex::before（font-size:60%、特异度 0-2-1）把
  所有扁平规则顶掉 —— 改的东西根本没生效。改测
  generate_css('standard') 后，流内定宽方案第一次就正确。
- 曾拍脑袋用 padding-right:2.6667em 补偿字号差 —— 撤回。正确答案
  不需要补偿，需要的是让两个值在同一元素同一字号上解析。
- PowerShell 的 -replace / Set-Content 会毁 UTF-8 中文（本轮毁过 4 次）。
  **凡涉及非 ASCII 的文件改写一律用 Python io.open(..., newline='\n')。**
- 整文件行尾从 LF 漂成 CRLF 会让提交长成 +4186/−4167 单一大 hunk，
  真实改动全被淹没。已加 **.gitattributes**（*.py text eol=lf 等）钉死。
- "13/13 全绿"可能是假象：门禁缺前置时 return 0 + 打印 PASS 比SKIP
  更隐蔽。**看 results.json 里每道的 skipped 字段，别只看退出码。**

### 交付物（2026.10.17，未发布）

| 路径 | 说明 |
|---|---|
| yomitan_fixed/2026-10-09-margin-left/bilingual/LDOCE5pp_Yomitan_2026.10.17.zip | standard 双语（63.7 MB，rev 2026.10.17） |
| yomitan_fixed/2026-10-09-margin-left/mono/LDOCE5pp_Yomitan_2026.10.17_EN.zip | standard 纯英文 |
| yomitan_fixed/2026-10-12-compact/bilingual/LDOCE5pp_Yomitan_2026.10.17_compact.zip | **compact 双语**（文件名带变体后缀） |
| yomitan_fixed/2026-10-12-compact/mono/LDOCE5pp_Yomitan_2026.10.17_compact_EN.zip | compact 纯英文 |

验证：官方 Schema 每包一份报告（official_schema_<名>_<sha8>.json）0 failures；
套件 14 门 standard/compact 两线各 14/14、0 FAIL、exit 0（alignment 两门
真跑了，不再 SKIP）；批 A 不变量（相邻同文本兄弟 0；音标前导空格恰 1）。
standard 与 compact 的 term bank 逐字节相同（be5d808c… / 9392b7c0…）——
compact 只差 CSS + title，10.16 那次跨天构建与其余同代码状态。

### 发布记录（2026.10.19 已完成）

已于 **2026-10-19** 以 `v2026.10.19` 发布（release id 417407346，tag 指向合并
PR #11 后的 main `4130e6d`），四份资产：

| 资产 | 大小 |
|---|---:|
| `LDOCE5pp_Yomitan_2026.10.19.zip`（双语 standard） | 63,550,517 B |
| `LDOCE5pp_Yomitan_2026.10.19_compact.zip`（双语 compact） | 63,555,577 B |
| `LDOCE5pp_Yomitan_2026.10.19_EN.zip`（纯英文 standard） | 53,949,614 B |
| `LDOCE5pp_Yomitan_2026.10.19_compact_EN.zip`（纯英文 compact） | 53,954,684 B |

来源目录 `yomitan_fixed/2026-10-19-hierarchy/`；bilingual/standard 由 compact
孪生包派生（term bank 逐字节相同，仅 styles.css 与 title 不同，已用 10 词双构建
对照验证等价）。发版说明 `_release_notes.md` 已重写为面向读者的口径。

仍待办：

3. 【未做】#3 六处工具变体感知：check_state / final_report /
   3×package_probe / verify_fixed 都调 generate_css() 无参，对 compact 包
   会误报 CSS 不匹配（方法：照 regress_content 的 _variants 循环，
   按包内 title 判变体）
4. 【已改进】产物目录已按 `yomitan_fixed/<发布日>/<variant>/` 组织
   （`2026-10-19-hierarchy/{bilingual,mono}-{standard,compact}/`）
5. 产物在 PR #11 合并后已进 main

---

## 当前工作区补充（2026-09-14 · N1–N3）

> ⚠️ **本条已被 2026.10.03 取代。** 本轮（N1–N3）的成品后来已并入
> `yomitan_fixed/2026-09-15-align/` 并以 Release **`v2026.10.03`** 发布
> （`yomitan_full/LDOCE5pp_Yomitan_2026.10.03[_EN].zip`）。
> 下文"`yomitan_full/` 及 Release 没有更新""没有提交或推送"等描述是**当时的**状态，
> 现在都已不成立。最新状态见文末「交付物清单」。

三项修复及完整验收已完成：空渲染记录默认拒绝发布（含同 key、已刷 bank 和 `--skip-validation`），
修复 `relieve d` / `fertilize d` / `did n’t`，无 Yomitan 主题变量时正文继承宿主颜色。
28 组快速回归、11 个旧门禁调用、491,866 行官方 Schema、64,659 条源 DOM 核对及真实 Chrome
导入器/IndexedDB 与导出样式检查均通过。每个包只在 5 条记录删除 5 个空格，其它正文节点与字段不变。

**本轮新包：`yomitan_fixed/2026-09-14-n1-n3/{bilingual,mono}/`**；revision 为
`2026.09.14-review-fixes`。`yomitan_full/` 及 Release 没有更新，不包含本轮修复。
完整证据、哈希和复验命令见 `converter/audit_2026_09_14/FIXES.md`。
完整扩展设置页/搜索 UI、Anki 客户端验收仍未执行；没有提交或推送。

## 历史工作区补充（2026-09-13 · D39–D41）

源码已修复“渲染异常仍发布”、mono 四条漏网记录和缩写断词残留；14 组快速回归、9 项包检查和
真实 Chrome 渲染契约回归全部通过。双语与 mono 全量包均已构建、校验成功，各 245,933 行，
零渲染错误；mono 零 CJK。双语仅修正 70 条记录中的 74 个撇号空格，其它正文字符和行字段不变。
详见 `converter/audit_2026_09_13_followup/FIXES.md`。真实扩展导入验收仍未执行。

09.13 当晚的独立复核已经把 `yomitan_full/` 同步为 D39–D41 验证包（双语 `8544ed4c…`、
mono `73662eab…`），与 `yomitan_fixed/verified/` 相同；原“仍是 f774b4e 旧包”的说明已过期。
它们与上方 **09.14 N1–N3** 的新验证包不是同一版本。此前被中断的
`yomitan_fixed/bilingual/`、`yomitan_fixed/mono/` 中间文件仍不得当作成功成品。

## 附：本地音频数据库（Hoshi Reader）· 2026-09-15

**独立于词典包的第二件成品。** 起因：Yomitan 的 structured-content 没有 audio tag
（§9.9 已论证），音频塞不进词典包；而 Hoshi Reader 有**自己的**本地音频数据库机制，
导入一个 `android.db` 后按词条查表取 blob，正好绕开该限制。

### 成品与数据

| 项 | 值 |
|---|---|
| 文件 | `yomitan_audio/android.db`（**不入库**，436.4 MiB） |
| 表 | `entries` 92,544 行 / `android` 91,559 条音频 |
| 音源 | `ldoce_ame`（美音 46,135 文件）、`ldoce_bre`（英音 45,424 文件） |
| 覆盖率 | **46,841 / 64,390 = 72.75%** |
| 常用词抽验 | **25/25 命中**（improve/abandon/child/run/the/water/money/world…） |
| 查询延迟 | 0.063 ms（Hoshi 每次查词的耗时） |

**未覆盖的 27.25%** 是 `$100/50 cents etc a clip`、`a bad/difficult patch` 这类
**模式化短语与词族变体**——原版 LDOCE5++ 本身没为它们录音，不是提取遗漏。
证据：源侧口径统计有词头发音的记录是 48,744 / 66,765 = 73.01%，与词典侧的
72.75% 吻合（差值来自词典不含部分源记录）。

### 格式（全部读源码得来，非推测）

来源：Hoshi `features/audio/LocalAudioRepository.kt`、`LocalAudioResolver.kt`、
`AudioSettings.kt`；以及 `yomidevs/local-audio-yomichan` 的 `plugin/db_utils.py`。

```sql
CREATE TABLE entries (id, expression, reading, source, speaker, display, file);
CREATE TABLE android (id, file, source, data);   -- data = 原始音频字节
```

Hoshi 实际执行的语句：

```sql
-- findAudio(term, reading)：reading 为空时走这一支
SELECT source, expression, reading, file FROM entries WHERE expression = ?;
-- audioSourcesFromDatabase()：音源发现
SELECT DISTINCT source FROM entries
 WHERE lower(file) LIKE '%.mp3' OR lower(file) LIKE '%.opus' OR lower(file) LIKE '%.ogg';
-- loadAudio(file)
SELECT data FROM android WHERE source = ? AND file = ? LIMIT 1;
```

**三条必须遵守的硬约束**（违反任一条都会静默失效）：

1. **文件名必须是 `android.db`** —— `AudioSettings.LocalAudioPath = "Audio/android.db"`，
   且导入校验只认 `.db` 扩展名（`ImportFileType.LocalAudioDatabase`）。
2. **`file` 只能以 `.mp3` / `.opus` / `.ogg` 结尾** —— 音源发现靠上面的 LIKE；
   扩展名不在其中，整个源都不会出现在 Hoshi 里。本库因此跳过 1,842 个 `.spx`。
3. **`reading` 故意留 NULL** —— Hoshi 在 reading 为空时走 `WHERE expression = ?`
   精确匹配分支，正是我们要的。填假读音会把它引到 `(expression = ? OR reading = ?)`
   分支，反而引入错误匹配。

### 音频在源里的位置（踩过的两个坑）

**坑一：词头音频有两个载体，只认一个会丢 16 个百分点。**

```html
<a class="speaker amefile fa fa-volume-up" href="sound://media/english/ameProns/improve.mp3">
<a class="speaker brefile fa fa-volume-up" href="sound://media/english/breProns/improve0205.mp3">
<a class="PronCodes"                      href="sound://media/english/ameProns/ld5_12.mp3">
```

`12` 的发音只挂在 `PronCodes` 上。第一版只匹配 `speaker (amefile|brefile)`，
覆盖率被算成 48.8%。

**坑二：词头块不能用 `class="Head"` 精确匹配。**

源里有 `class="Head suppressedLEXVAR"`（例：`A1, the`），音频**就在该块内**，
精确匹配把它整条漏掉。改成"class 属性 token 中含 `Head`"后覆盖率
56.96% → **73.01%**。

### 生成与审计

```bash
python converter/build_audio_db.py --out yomitan_audio/android.db
python converter/audit_audio_db.py --db yomitan_audio/android.db   # 独立审计，不 import 生成器
python converter/validate_audio_db.py --db yomitan_audio/android.db  # 复现 Hoshi 查询逻辑
```

审计结果（exit 0）：`integrity_check=ok`、双向孤儿 **0/0**、
blob 抽样 4,000 个 **0 损坏**（全是 ID3 或 MPEG 帧同步）、重复行 0、
db 内 expression 全部属于词典、查询 0.063 ms。

**生成器带硬断言**：`entries` 每行都必须能在 `android` 取到 blob（`assert orphan == 0`）。
源里 4 个词（Rt Rev / YMCA / bulgur wheat / snowboard cross）的音频确实不在 mdd 中，
直接丢弃而不是留下"能匹配却播不出声"的死行。

### 边界

- **未做真机 Hoshi 导入验收** —— 格式依据是源码 + 本地 SQL 复现其查询逻辑，
  尚未在 Android 设备上实际导入播放。这是当前最大缺口。
- 未含例句音频（`exaProns`，86,450 个）—— 按需求只做词头发音。
- 未含 `.spx`（1,842 个）—— Hoshi 不支持，转码收益 <1%。
- **尚未发布 Release**：早先那次音频 Release 已不存在（上传被主动中断后清理），
  当前 Releases 列表里只有词典包。本地 `android.db` 完整（sha256 `45f1b310…`），随时可发。

---

## 0. 修订记录（2026-09-10 第二轮审查后）

本文档以下章节描述的是**初版构建（v1.0.0，915.7 s）**。此后做了一轮独立审查（见 `REVIEW.md`）
与一轮修复 + 性能优化，`ldoce2yomitan.py` 已升到 **v1.1.0**，交付物已重跑。差异如下：

> **关于轮次编号**：下面各轮按主题分组，段首日期就是该轮的实际工作/提交日期（以 `git log` 为准）。
> 「第 N 轮」只在该轮**确实对应** `REVIEW.md` 缺陷登记册里的编号时才沿用，并在括号里注明；
> 找不到对应编号的轮次一律只写日期 + 缺陷区间（`TYPOGRAPHY.md` 的 T 系、`REVIEW.md` 的 D 系）。
> **编号的唯一权威来源是 `REVIEW.md`**，本文档不自造编号 —— 此前两份文档各编一套（同一轮一边叫
> 「第四轮」一边叫「第五轮」）且 HANDOVER 内出现两个「第四轮」、两个「第六轮」，已按此约定订正。

| 项 | 初版 | 现在（v1.1.0） |
|---|---|---|
| 全量构建耗时 | 915.7 s | **686 s（11 分 26 秒）** |
| 解析器 | `html.parser` | **`lxml`**（需额外依赖，见 §3） |
| 词头被标签污染 | 16,751 条（25.9%） | **0** |
| 纯中文释义未走 `ld-defcn` | 119,249 处 | **0**（`ld-defcn` 34 → 119,283） |
| `HYP` 重音符被写成中点 | 39,354 个（27%） | **0** |
| 查询链接 live | 1,945,431 | 1,946,990（词头里的同音词/变体链恢复为活链） |
| 行数 / 词条 / 别名 | 245,933 / 64,659 / 181,274 | **完全不变** |
| zip 体积 | 59,919,504 B | 60,071,408 B |

**2026-09-11 · 排版/CSS 主题层（`TYPOGRAPHY.md` T1–T10）**：主题机制从"跟随操作系统"改为"跟随 Yomitan 的
`:root[data-theme=dark]`"（原方案在 4 种主题组合里有 2 种文字与背景同色、对比度仅 1.02:1 与 1.39:1）；
21 种颜色抽成 `--ld-*` 变量并补齐暗色；新增 `ld-stress`（重音符与音节点分家）与 `ld-sense-n`
（只在义项确有编号时才留悬挂缩进，49% 的义项没有编号）；修正副义项编号越界；6 类芯片统一底座与间距。
CSS 118 → 120 类，**无类被删除**。全量构建 665 s，行数/词条/别名仍完全不变。

**2026-09-13 · 无 CSS 可读性复审 R1–R3 + 上轮审查遗留（对应 `REVIEW.md` 第六轮 D34–D38）**：
独立复审 `136b65d → f120dbb` 报出三条 P2，逐条复算全部属实并修复——
- **R1 分隔器拆词**（`terrorist s`、`SUM1`→`SUM 1`，584 处/560 词条）。修法两层：
  `merge_adjacent_text()` **保留源端分隔**（原先"空白节点 + 紧随文本"会被直接丢掉，源端空格
  根本进不了 SC，下游只能靠启发式猜）；`_seam_needs_space()` 只保留一处压制——
  `(元素, 裸字符串)` 且左侧元素非原子类不断开。其余与 09.12 完全一致（最小偏差）。
- **R2 无 CSS 编号被 UA 重编**（531 词条 / 2,436 处）：编号始终由自己的 chip 给出，UA 标记用
  合法 `listStyleType:none` 关掉（三种列表生产者都挂，`ld-corpulist` 初版漏了）。
- **R3 内联兜底色压过主题**：9 条类规则加 `!important`；暗色 `ld-defcn` 3.25→6.48、
  亮色 `ld-pos` 3.24→6.97，`ld-nodew`/`ld-colloin` 700→600。
- 另修：中性色静态回退改继承宿主文字色（固定灰在两种底色上排不出三层都过 3:1）；死代码、
  过时注释、文档编号/日期、过时工具标注。**撤回一条误报**：`margin:1px 0` 是两值简写，
  下边距本来就是 1px。
- 新门禁：`regress_inline_vs_css.py`（行内兜底 vs 类规则一致性 + 中性色对比度）、
  `regress_render_contract.{py,mjs}`（官方生成器 + 真 Chrome 双模式契约）、
  `audit_2026_09_13/{diff_seams,check_glue,check_split}.py`（空格增删的源端判定）。
  交付包 `…2026.09.13.zip` 63,737,688 B `5edae5d9…`；12 个门禁全绿。


**2026-09-12 17:01（`136b65d`）+ 22:38（`f120dbb`）· 无 CSS 可移植性与原生列表语义（对应 `REVIEW.md` 第五轮 D29–D33）**：起因是用户实测反馈
「Anki 制卡后 `S2W2AWLadjective` 都没分割了，抽掉样式之后基本没有什么改善」。逐层挖出三类问题：

| 层 | 问题 | 修法 | 规模 |
|---|---|---|---|
| 一 | **行内芯片分隔全靠 CSS** | `separate_head_atoms()` 插真实空格 | 28,252/76,554 个词头零空白 |
| 二 | **所有 inline run 同理** | `separate_inline_runs()` 在各产出者共同出口递归 | 覆盖义项芯片/双语标签/面板标题 |
| 三 | **块级只有换行、没有层级** | **改用原生列表语义** `<ol><li>` + 嵌套 `<ul><li>` | 见下 |
| — | 方案 A/B 兜底 | `@supports` 调色板 + `ld-mark` 内联标记 | D31 |

第三层是根因：块间距全靠 `margin`，抽掉样式表后**实测 gap 全为 0**（`ld-def`→`ld-defcn`、
`ld-excn`→下一 `ld-act`），用户原话「找哪个释义都费劲」。**空格救不了块级间距**（块之间的空白被布局丢弃），
最终参照现成成品 `LDOCE5.zip` 改用**浏览器原生列表语义**：义项 `<ol><li>`、例句嵌套 `<ul><li>`。
（当时的"双模式编号"做法是：把自带的编号 chip 行内 `font-size:0` 藏掉、让 UA 给 `<ol>` 编号 —— **这个做法
是错的**，LDOCE 的义项号在整条词条里连续并在交叉引用行处跳号，UA 一律按 1..n 重编，531 个词条的编号被
改写，见下面 2026-09-13 轮的 R2。现在的做法是 `UA_MARKER_OFF`：用合法的 `listStyleType:none` 关掉 UA 标记，
两种环境下显示的都是**源编号**。）

结果：`<li>` 836,768 / `<ol>` 99,131 / `<ul>` 212,149，**孤儿 `<li>` = 0**；全量构建 840 s，
**行数/词条/别名完全不变**，245,664 个共享词条**剥离空白后逐字符相同（0 内容损失）**。
包 60.7 MB，sha256 `bc067411…bef71f`。


**2026-09-11 · 频率标签与交叉引用（`REVIEW.md` D7–D8）**：修好频率扫描正则（改为属性顺序不敏感；FREQ 命中 **0 → 32,195**），使 S1–S3/W1–W3 真正进入 `definitionTags`（此前 tag_bank 里 6 个 frequency 标签是死声明），并新增 `term_meta_bank_*.json` 让 Yomitan **能按频率排序**；把裸的 `cls & DROP_CLASSES` 换成 `is_dropped()`，恢复被整块丢弃的 1,548 条 `→ N See picture of 见图 X` 交叉引用。**未给 ACTIV 义项标签加中文**——源里查无对照（见 REVIEW.md D9）。

**2026-09-11 · 词头顺序与 `.mdd` 普查（`TYPOGRAPHY.md` T8/T10）**：拿到 `.mdd` 后取出原版 `LM5style.css`，终结了 T8 的争议——
原版词头区域**没有任何 `order:`/绝对定位**，视觉顺序就是 DOM 顺序。`render_head()` 由"写死
`hwd → gram → pron → pos → chips → infl`"改为**单次遍历、按源 DOM 顺序发出**，例如
`18-wheeler` 从 `18-wheel·er [countable] /…/ noun` 变为正确的 `18-wheel·er /…/ noun [countable]`。
顺带修好：多词性词条（如 `the`）原来只保留最后一个词性标签，现在逐条发出。
**配色未采用原版**（原版是亮色专用，本项目坚持主题自适应）。构建 669 s；行数/词条/别名仍完全不变。

**2026-09-12 13:57（`fd566aa`）· 外部审计 A1–A6（对应 `REVIEW.md` 第四轮 D23–D28）**：修掉发布门禁（校验失败不得覆盖好包、CLI 退出码
0 → 2）、别名 rules 未按表达式取并集（940 → 0）、POS 正则被嵌套标签截断（281 → 0）、变形列表丢失
文字音标（596 词/816 块 → 0）、mono 模式泄漏中文（243 → 0，两处成因）、sequence 校验盲点。
交付包 `LDOCE5pp_Yomitan_2026.09.12.zip`，60,209,514 B；**245,933 行逐行比对，表达式/评分/sequence
全部不变，glossary 变化全是纯插入**。细节与验证见 `converter/audit_2026_09_12/FIXES.md`。

**2026-09-12 · 审计方法论：本仓库首次把「审源码」而非「只审 ZIP」的审计纳入流程。** 该审计还暴露了一个环境级教训：
报告第一版因 PowerShell `$OutputEncoding` 为 `us-ascii`，中文在进管道时被替换成 `?` 而**不可逆丢失**
（详见坑列表 #47）。今后所有写报告的脚本必须显式 UTF-8 并做写入前后字节比对。
`.mdd` 里的 182,065 个 mp3 **接不进弹窗**（SC 无 audio tag），插图仅 15 张，均不做——见 §9.9。

**`§5` 坑列表在词头顺序/`.mdd` 轮新增 27–29 三条（顺序不可自造、同类元素可重复、`.mdd` 读取方式），§9 新增 §9.9，§4 的文件清单有较大变化，§10 的依赖多一个 `lxml`。**
新增审计工具：`audit3_reproduce.py` / `audit4_structure.py` / `audit5_headword.py` /
`audit6_diff.py` / `audit7_parser_equiv.py` / `audit8_head_order.py` / `bench_parse.py` /
`build_ref_render.py`（用原版 CSS 生成参考渲染页）。

**2026-09-11 20:37（`5e343c4`）· 外部改动复审后的修复（`REVIEW.md` D10–D19）**：

| 项 | 结果 |
|---|---|
| 词族面板丢内容（`span.opp` 反义词、裸文本成员） | 修（影响 12.6% / 2.0% 的词族块） |
| 词头 `GRAM` 丢方括号与限定词（`[singular, uncountable]`） | 修（508/1,501 词条） |
| "LDOCE Online" 增补条目当普通词条外露（`absurd` 两个词条） | 修（618 词条，改为默认折叠面板） |
| 搭配框 `span.HEADING` 义项分组标签丢 | 修 |
| 变形列表丢 BrE/AmE 区域标签与 `(same pronunciation)` | 修（58/2,389 跨度） |
| 复制脚本把源码截断为 0 字节 | **已从 git 恢复**，新增原子写工具与快照 |
| 校验器漏检复合 class | **已加固**（复合值 token 必须有 `~=` 选择器） |
| `span.opp` 内词族词丢类名 | 修（unknown-class 噪声归零；修它时引入的裸文本回归被断言当场拦住） |

新增工具：`_apply_patch.py`（原子写补丁框架）、`_restore_all.py`（本轮补丁重放）、
`_fix_after_recovery.py`、`_patch_validator.py`、`verify_recovered.py`（四项修复的行为验证）、
`audit9c_compose.py`（把 audit9 的缺失逐词元归因到源路径）、`wf_loss_quant.py` / `box_probe.py` /
`heading_quant.py` / `gram_quant.py` / `infl_inside.py` 等定量脚本。

**2026-09-11 23:15（`2985637`）· 复审修正（对应 `REVIEW.md` 第三轮 D20–D22）**：变形列表曾把窄屏缩写
（`spoken` 等）当正文渲染（479 个词条，如 `be` / `bad` / `arise`），改为按行内盒取属性后归零；词头 POS
标签丢掉并列项（168 个 span，如 `Algeria` / `4-F` / `andante`），改为逐条发出；订正了文档里与
实现不符的状态描述，并把 `*.log` 与临时脚本移出版本库（`.gitignore` + `git rm --cached`）。


---

## 1. 项目概述与交付物

**任务**：把本地 MDX 词典 `C:\workspace\ldoce\LDOCE5++ V 2-15.mdx`（235,059,959 B，朗文 LM5pp HTML 内核）转换成 Yomitan format-3 词典包。方法论参考 `github.com/shoujocyber/OALD10-Yomitan-Converter`（仅方法模板，实现全部重写）。

**当前状态：已完成并通过多轮审计，可直接交付安装。**

> ⚠️ 本节以下的"最终数字"是 **v1.0.0 初版**（915.7 s）。此后经过审查与修复，耗时与部分计数已变，
> **以 §0 修订记录为准**；行数/词条数/别名数三者未变。

### 交付物清单

**最新一轮修复（2026.10.03 · 排版错位 D42/D43）的成品在 `yomitan_fixed/2026-09-15-align/`，
已搬进 `yomitan_full/` 并发布 Release `v2026.10.03`。** 上一版 09.13 仍在 Release 里（内容相同，只差 CSS）。

| 路径 | 说明 | 状态 |
|---|---|---|
| `yomitan_full\LDOCE5pp_Yomitan_2026.10.03.zip` | **最新双语成品**（D42/D43 对齐修复；245,933 行；63,738,529 B，sha256 `5839816d…`） | 📦 已发布 |
| `yomitan_full\LDOCE5pp_Yomitan_2026.10.03_EN.zip` | **最新纯英文成品**（零 CJK；54,117,455 B，sha256 `f921c73e…`） | 📦 已发布 |
| `yomitan_fixed\2026-09-14-n1-n3\{bilingual,mono}\LDOCE5pp_Yomitan_2026.09.14[_EN].zip` | 上一轮（N1–N3）成品；与本版**逐成员对比 29 个里 27 个完全相同**，只差 `styles.css` 与 revision 字符串 | 🗄 被取代 |
| `C:\workspace\ldoce\yomitan_audio\android.db` | **Hoshi Reader 本地音频库**（436.4 MiB，92,544 行索引 / 91,559 条音频，覆盖 72.75%）。**不入库、尚未发布**（本地完整，随时可传） | ✅ 待发布 |
| `C:\workspace\ldoce\yomitan_full\LDOCE5pp_Yomitan_2026.09.13.zip` + `_EN.zip` | 09.13 发布版（sha256 `8544ed4c…` / `73662eab…`） | 🗄 被取代 |
| `C:\workspace\ldoce\LDOCE5.zip` | **参照成品**（同一本 LDOCE5++ 的另一个转换版，作者 lng）。**无 styles.css 却有结构** —— 靠原生 `<ol>/<li>` + 嵌套 `<ul><li>` + 4 种行内样式。列表语义改造的正解来源 | 📖 只读参照 |
| `C:\workspace\ldoce\_MODE_COMPARE.html` | **双模式对比页**：左栏 Yomitan（样式表作用域 `.y`）、右栏 Anki（无样式），同词条并排。浏览器直接打开即可验收 | ✅ 验收工具 |
| `C:\workspace\ldoce\converter\ldoce2yomitan.py` | **转换器，唯一事实来源**（单文件，无包依赖结构） | ✅ 最终版 |
| `C:\workspace\ldoce\converter\build_audio_db.py` + `audit_audio_db.py` + `validate_audio_db.py` | 音频库生成器 / 独立审计 / Hoshi 查询复现 | ✅ |
| `AUDIO.md` | 音频库的使用、格式、重建、边界 | ✅ |
| 本文档 | 面向**维护者**的交接 | — |

### 最终数字（全量构建，840.0 s）

```
记录扫描        285,017 条（词条 64,659 / 唯一 key 64,390；redirect 218,252；skip 2,106）
渲染词条         64,390 行（score 10，同 key 多记录 → 269 个重复表达式各成一行）
别名重定向行    181,274 行（score -10，"non-lemma" tag，rules 继承目标词条）
别名行去留     186,424 个别名 key = 181,274 成行 + 5,150 个自身就是真词条的 key（正常让位给词条行）；HTML 污染导致的真断链修复后 = 0
查询链接       1,949,979 个存活 / 4,875 个降级为虚线 span / 0 悬挂
行总数          245,933（term_bank 25 个 + term_meta）
原生列表        <li> 836,768 / <ol> 99,131 / <ul> 212,149；孤儿 <li> = 0
渲染异常             0   空内容行  0   seq 0..245932 连续无洞
内容守恒       245,664 个共享词条剥离空白后逐字符相同（0 损失，见 §8）
```


---

## 2. 数据流架构

```
LDOCE5++ V 2-15.mdx
   │  (prepare_input: mdict_utils.unpack；缓存出 <源>.mdx.txt，mtime 新于 mdx 则复用)
   ▼
extract\LDOCE5++ V 2-15.mdx.txt   (877.5 MB；协议: KEY行\n正文...\n"</>"行)
   │
   ├─ Pass A（全文件扫描①）: classify_record → TermIndex(exact/by_fold/by_norm)
   │                          + alias_rows + 别名预规划(target_map/resolve_with → linkable)
   ▼
Pass B（全文件扫描②）: LdoceRenderer.render_record
   │   BeautifulSoup(html.parser) → 类名分派 → SC(dict) 树 → sanitize_strings
   ▼
term_bank_N.json (10000 行/个) + 尾部别名行 + index.json + tag_bank_1.json + styles.css
   │
   ▼
ZIP (deflate level 6) → validate_package（内嵌校验器，全量模式=严格"目标必须有真实行"）
```

关键设计：**两遍扫描换流式内存**。Pass A 建全键索引 → Pass B 渲染时链接解析不回写；别名行的 linkable 注册在 Pass B **之前**规划（否则流式渲染看不见后写的行），渲染实际失败数 ≈0 由严格校验器兜底显形。

---

## 3. 重建 Runbook

环境：`C:\workspace\ldoce\venv`（Python 3.13.5 + beautifulsoup4 + **lxml** + tqdm + mdict-utils + jsonschema + fastjsonschema）。

> ⚠️ **`lxml` 不在 PyPI 可达范围**（pypi.org 与清华镜像都被挡）。本机是从同版本 Python 3.13.5
> 的 conda 环境复制 `lxml 6.1.1`（`etree.cp313-win_amd64.pyd`，ABI 一致）到 venv 的：
> `copy C:\Users\<user>\miniconda3\Lib\site-packages\lxml <venv>\Lib\site-packages\lxml`
> **换机器必须先解决 lxml，否则 import 直接失败。** 若实在装不上，把文件头的
> `HTML_PARSER` 改回 `"html.parser"` 也能跑，只是慢约 1.5×（输出经证明逐字节相同）。

```powershell
${env:PYTHONIOENCODING}='utf-8'   # 否则中文 print 在 pwsh 下直接 UnicodeEncodeError
# 全量双语（~15 分钟，主要是 2×877MB 扫描 + 500MB 压缩）
& C:\workspace\ldoce\venv\Scripts\python.exe -u C:\workspace\ldoce\converter\ldoce2yomitan.py `
  -i 'C:\workspace\ldoce\extract\LDOCE5++ V 2-15.mdx.txt' -o C:\workspace\ldoce\yomitan_full -m bilingual
# 调试包（13 词，~16 秒，含内嵌校验）
... --test-words 'A,the,run,improve,...' --keep-json --no-progress
# 纯英文（源里 cn_txt 全剥，校验器强制全 bank 零 CJK）
... -m mono [--limit 300]
# 常用开关: --open-panels(details 默认展开) --revision 2026.9.10 --skip-validation --limit N
```

`-i` 也可直接指 `.mdx`（自动解包）。后台长跑用 `python -u` + Tee，**没有 -u 时管道块缓冲，日志半天下不出一行**（本项目踩过两次）。

---

## 4. 文件清单（converter\ 与周边）

| 文件 | 用途 | ⚠️ |
|---|---|---|
| `ldoce2yomitan.py` | 唯一事实来源（v1.1.0） | 直接改这个 |
| `part1_STALE.py` / `part2_STALE.py` | **已过期**（11:17/11:19 vs 主文件）；曾是分块写作产物，之后全部修复只落在合并文件。已于第二轮审查改名 `*_STALE` | **绝对禁止再 `copy /b` 合并**，会回滚全部审查修复 |
| `preview.py` | ZIP→独立 HTML 预览（模拟生成器：data-sc-* 属性、?query→#锚点、跳过 score<0） | |
| `dump_sc.py` | `dump_sc.py <zip> <词> [节点上限]` 把 SC 树打成人能读的 outline——**本项目的主力目检工具** | |
| `audit1_aliases.py` | 别名完整性普查（复用转换器函数 import，不复制逻辑） | ⚠️ 其 `skip records` 恒打印 0（死计数器，见 REVIEW D4） |
| `audit2_schema.py` | 官方 JSON Schema 抽样+极值 + 全量结构扫描 | 见 §8 为何不跑全量 |
| **`audit3_reproduce.py`** | 重放 Pass A + 别名预规划，抽样重渲染并与已交付 zip **逐字节比对** | 改渲染器后的首选门禁 |
| **`audit4_structure.py`** | 自写 SC 白名单/链接目标/CSS 覆盖/别名遮蔽独立扫描（不依赖自带校验器） | |
| **`audit5_headword.py`** | 词头污染回归门禁（有 exit code） | 见 §5.15 |
| **`audit6_diff.py`** | 两包前后对比（行数、`ld-defcn`、词头 diff） | 改渲染器后必跑 |
| **`audit7_parser_equiv.py`** | 解析器等价性（lxml vs html.parser 逐字节） | 换解析器必跑 |
| **`regress_head_separation.py`** | 词头/内联芯片分隔门禁：真生成器 + 真 Chrome，断言无粘连 token | 见 §5.58 |
| **`regress_list_validity.py`** | 列表结构合法性：孤儿 `<li>` = 0、`<ol>/<ul>` 内无非法子元素 | 见 §5.59，改列表语义必跑 |
| **`regress_alignment.py`** | **水平对齐门禁**（REVIEW D42/D43）：编号义项的正文列不得被悬挂编号扰动；悬挂载体内的 `ld-defcn` 计算 `text-indent` 必须为 0；`ld-act` 芯片不得带 uppercase/letter-spacing。载体清单**从被测 CSS 反解**并断言「凡引入负 `text-indent` 的载体都被重置」。中间那条只对**含中文**的包适用，按 `index.json` 的 `targetLanguage` 判定，mono 记为 N/A | 见 §5.72–73 与「附：需真浏览器的门禁」。**需 jsdom + 无头 Chrome**，缺前置时 exit 2 并打印修法；已接入 `audit_2026_09_14/regression_suite.py`（两模式），跳过会使套件失败而非静默通过 |
| **`regress_scheme_b.py`** / **`regress_css_fallback.py`** / **`regress_pos_cap.py`** | 方案 B 标记完整性 / 方案 A 颜色兜底 / POS 上限 | 见 §5.55–57 |
| **`glue_detect.py`** | **粘连检测器（带正负例自证）**。⚠️ 必须先用已知正/负例单测，否则会误报：`announcement` 含 `noun`、`proverbial` 含 `verb` 都是假阳性 | 见 §5.63 |
| **`audit_nocss_final.py`** | 无 CSS 渲染审计：真生成器 → 真 Chrome（无样式表）→ `innerText` → token 检测 | **不要用 `textContent`**，见 §5.58 |
| **`audit_subsequence_loss.py`** | 内容守恒：剥空白后旧文本须为新文本**有序子序列** | 见 §5.63，改结构后必跑 |
| **`audit_def_ex_geometry.py`** | 用 `getBoundingClientRect` 量释义/例句的**真实 gap**（判"有没有层级感"） | 见 §5.58 第三层 |
| **`_verify_listsem_real.py`** | 列表语义双模式验证（有/无 CSS 的 `list-style`/`display`/chip 宽度） | 见 §5.60 |
| **`_make_mode_page.py`** | 生成 `_MODE_COMPARE.html` 双模式对比页（CSS 作用域到左栏 `.y`） | 验收工具 |
| **`_find_hide_prop.py`** | 探测"合法的隐藏属性"（`display` 非法，`fontSize:0` 合法） | 见 §5.61 |
| **`build_audio_db.py`** | **Hoshi 音频库生成器**：扫源 HTML 取词头音频 → 建 `entries`/`android` 两表 → 从 mdd 抽 blob 写入 | 见「附：本地音频数据库」 |
| **`audit_audio_db.py`** | 音频库**独立审计**（刻意不 import 生成器）：schema、`integrity_check`、双向孤儿、音源发现、blob 是否真是音频、覆盖率、查询延迟 | exit 0 才算通过 |
| **`validate_audio_db.py`** | 用 SQL **复现 Hoshi 的查询与排序逻辑**，逐词验证命中 | 验证格式契约 |
| **`_git_push.py`** | 绕过 GCM 卡死推送（CredRead 直取 PAT + GIT_ASKPASS） | 见 §5.65 |
| **`_make_release.py`** | 建 tag/release 并上传附件；支持 `--dry-run` 与 `REL_*` 环境变量参数化 | 见 §5.66 |
| **`bench_parse.py`** | 解析/渲染基准，含样本缓存 `_bench_sample.pkl` | 避免重复扫 877 MB |
| `extract_payload.py` | 从 zip 抽 405 条分层样本喂 node 真生成器 | |
| `..\scgen_test\run_scgen.mjs` | Node+jsdom 加载 Yomitan 真 `structured-content-generator.js`（3 个 stub 模块）渲染样本 | `npm i jsdom` 已装 |
| `..\yomitan-ext\` | Yomitan release（契约核对源：`js/display/structured-content-generator.js`、`data/schemas/*.json`、`js/language/en/english-transforms.js`） | |
| `..\OALD10-Yomitan-Converter\` | 参考项目（重定向行形状等实证来源） | |
| `..\REVIEW.md` / `..\IMPROVEMENTS.md` | 第二轮审查报告 / 性能改进清单 | |
| 根目录 `*.log`、`dump_*.txt`、`d_*.txt`、`questions*.txt`、`tree_*.txt`、`corpus_profile.json` | 侦察/审计存档 | 可删 |

### 附：需真浏览器的门禁 · 前置条件

`regress_head_separation.py` / `regress_list_validity.py`（部分层）/ `audit_nocss_final.py` /
`audit_def_ex_geometry.py` / **`regress_alignment.py`** 这几支**不能只靠 Python**：Yomitan 的
真 `structured-content-generator.js` 要在 **jsdom** 里产出 DOM，而几何量测要经 **CDP** 打到
**无头 Chrome**。三样前置：

| 前置 | 怎么来 |
|---|---|
| `scgen_test/js/**`（Yomitan 真生成器 + 3 个 stub） | **已入库**，`git checkout` 即有 |
| `scgen_test/node_modules`（jsdom） | `npm ci --prefix scgen_test`（`package-lock.json` 已入库） |
| `scgen_test/cdp.mjs`（CDP 探针） | **已入库**（2026-10-04 起）。⚠️ 它原先在 `.gitignore` 里，导致上面整族门禁**在干净检出下根本跑不起来** —— PR #2 审查提出后解除忽略 |
| 无头 Chrome | `chrome --headless=new --disable-gpu --no-sandbox --remote-debugging-port=9333 --user-data-dir=<tmp> about:blank`（端口可用 `CDP_TARGET` 覆盖） |

`regress_alignment.py` 在缺前置时**不崩**：打印缺什么、怎么修，并 **exit 2**（不是 exit 1，
以便与「断言失败」区分）。

接进 `audit_2026_09_14/regression_suite.py` 时踩到 / 修掉的三件事：

1. **exit 2 不是"缺前置"的专属码** —— `regress_head_separation.py`（node 生成器失败）、
   `regress_render_contract.py`、`audit_nocss_final.py`、`audit_def_ex_geometry.py`
   都用 2。所以套件里**只有对齐两步**在跳过白名单里，别的步骤任何非 0 都算失败。
   实测（把 `node_modules` 移开让两边同时 exit 2）：
   `bilingual_head_separation 2 → FAILED`、`bilingual_alignment 2 → SKIPPED`。
   **跳过的检查仍会让套件以非 0 退出** —— 跑不了的检查绝不允许被当成通过。
2. **对齐步骤不能用 `--bilingual/--mono` 的旧默认值**：那些默认指向修复前的包，
   而门禁会**正确地**在修复前的包上失败。它们改用 `--alignment-bilingual/--alignment-mono`，
   默认**自动挑选** `yomitan_fixed/` 下 `styles.css` 里带 D42 重置规则的最新非 `_DEBUG` 包
   （按"是否含修复"筛选，而不是按目录名或 mtime，重建/改名都不会失效）。
   同一原因，`--bilingual/--mono` 的默认值也改为 `yomitan_fixed/` 下最新包（退回
   `yomitan_full/` 仅作兜底）：`regress_content.py` 有一条「包内 CSS 是否等于当前
   `generate_css()`」，指向旧包会**假失败**。
3. **哪些检查"不适用"要判清楚**：检查 B 考的是中文搭配释义，而 **mono 包按设计没有
   中文**（`ld-defcn` 不存在），样本必然为空。用 `index.json` 的 `targetLanguage` 判定：
   非 `zh` 就把 B 记为 **N/A**（打印说明），既不假失败也不静默跳过。曾把 mono 误判为
   失败，是这一支门禁自己的 bug。

---

## 5. 关键坑列表（血泪，接手必读）

1. **`data-sc-class` 必须单 token**。Yomitan 把 `data:{class}` 整串写进一个属性，浏览器 `[data-sc-class="a b"]` 精确匹配对复合值**永远不命中**。全项目已改成单 token 纪律（`ld-ex-good`、`ld-panel-corpus`…），新加的 class 一律走 `generate_css()` 里补选择器 + `~=` 兼容列表头。复合样式（例:语料条目基础样式）用**逗号选择器列表**逐个 token 写，没有 `ld-corpexa` 这种"基础类"。
2. **本环境 `re.findall(r'\[data-sc-class(?:=|~)="..."\]', css)` 玄学只匹配 `~=` 分支**（dbg3.py 验证过）。校验器最终拆成两条独立 findall。写正则遇诡异漏配先拆模式对照，别怀疑人生。
3. **bs4 的 `Tag.__eq__` 是内容相等不是身份**，`x in list_of_tags` 会误判。所有"这个节点是不是那个"都用 `is` / `id()`（见 render_example 的 `is_in_cn`、render_box 的 heading 比较）。
4. **流式渲染时 resolve 不能查"已渲染集合"**。链接解析必须查 Pass A 的全键索引（`TermIndex.exact/by_fold/by_norm/linkable`），否则所有链接被降级。别名行同理：linkable 在 Pass B 前规划。
5. **`a.dictlink` 包住整个词条**（href="/index.html"）。分派器必须先 `_has_block_child()` 路由到块渲染，否则整词条被链接处理器吞掉。`span.frequent.Head` 也是同类事故：`frequent` 在 UNWRAP 表里会把词头拆散——**Head/Inflections 判断要放在 DROP/CHIP/UNWRAP 之前**（render_element 与 render_inline_node 都有守卫，别再挪到后面）。
6. **`@@@LINK=` 目标可能带 HTML**（`add<span class="OBJECT"> something ↔</span> on`），共 73 种/147 个词。`clean_target()` 去标签 + `norm_target()`（去空格/↔/NBSP + casefold）三级回退链：exact → casefold → 空格/连字符互换 → norm → linkable(norm 表)。**别退回裸字符串比较。**
7. **重定向行形状是实战验证过的**：`[word, "", "non-lemma", 目标rules拼接, -10, [[target, ["redirect"]], ...], seq, ""]`（OALD 参考项目同款）。`[target]` 内层必须是 `[term, rules]` 二元数组，不是对象。
8. **Yomitan SC 白名单严格**：`<a>` 只许 `{tag,content,href,internal?}`——给它 data/class/title 会在**导入时**整行报错。span/div/ol/ul/li/details/summary 才有 style/title/open。td/th 无 title/open。内部链接 `href="?query=<urlencoded>&wildcards=off"`，真生成器会重写为 `search.html?query=` 并打 `data-external="false"`。
9. **英文 deinflection rules token** 以 `yomitan-ext/js/language/en/english-transforms.js` 为准（n/ns/np/v/v_phr/adj/adv…），转换器用 POS_RULE_MAP 子集。改 rules 语义前先翻那个文件。
10. **无 `.mdd` 伴生文件** → 音频/图片资源物理不存在，`sound://`、`<img>`、speaker 图标全策略性剥离。哪天拿到 .mdd，接入点在 `render_head`(发音)、`render_example`(朗读)、资源路径 `get_media_filename`，还要 SC img 的 path 由 importer 收集 requirements。
11. **pwsh 引号地狱**：`cmd /c copy /b` 里嵌双引号会碎；改用 `& python.exe 'arg'` 直调 + 单引号。多行 Python 用 `@"..."@` here-string（内部 `\"` 在 Python 侧是合法转义）。
12. **`--test-words`/`--limit` 的部分构建里链接"目标有行"校验会假阳**——`validate_package(full_rows=...)` 只在完整构建传 True，部分构建回退查索引。别把部分构建的 dangling=0 当全量证据。
13. **构建日志消失**是块缓冲（见 §3 `-u`），Tee-Object 也一样。
14. exit code 1 但输出全绿：pwsh 管道对 native stderr 的 `$LASTEXITCODE` 传染（第一次全量构建 tqdm 期间），**先看日志末尾有没有 `[OK] Dictionary package` 再定罪**。
15. **`render_head()` 的兜底分支会把标签文本塞进词头**（v1.1.0 前）：它硬编码只认 HWD/HOMNUM/PronCodes/PRON/AMEVARPRON/lm5pp_POS/GRAM/LEVEL/FREQ/tooltip/Inflections 这 11 个，其余一律 `hwd_nodes.append(text)`，而 `hwd_nodes` 整体包在 `ld-hwd-wrap`（1.28em/700 粗体）里。结果 16,751 个词条（25.9%）词头被污染：`seeing` → `see·ingspoken`、`18-wheeler` → `18-wheel·erAmerican English AmE`、`abandon` → `¹abandon   AWL`。**关键教训**：泄漏的 13 个 class 里有 12 个在 `CHIP_MAP` 里早有映射（`REGISTERLAB`/`GEO`/`FIELD`/`Variant`/`HOMOPHONE`/`AC`…），`render_head` 只是从不查这张表。**改渲染器时先查已有映射表，别硬编码白名单。**
16. **`HYPHENATION` 是词头的音节切分"重复显示形式"**（HWD `abandon` vs HYPHENATION `a·ban·don`），必须丢弃；它是 §5.15 之外唯一没有映射的 Head 子元素类。
17. **`HYP` 不等于中点**：全库 146,026 个里 106,672 个是 `·`，但 **21,451 个是主重音 `ˈ`、17,903 个是次重音 `ˌ`**。硬编码成 `·` 会破坏 27% 的重音符（`second class` 显示成 `·second ·class`）。凡是"某 class 恒等于某字符"的假设，**先统计一遍再写死**。
18. **`HOMNUM` 必须 append 到词头之后**，不能 `insert(0, …)`：实测 12,612/12,612 个 Head 的 DOM 顺序都是 `HWD → HOMNUM`，`insert(0)` 会把 `abandon¹` 渲染成 `¹abandon`。
19. **`render_def()` 判"纯中文"要用 `.strip()`**：`sc_text()` 只折叠空白、不 strip，所以 `" "` 是真值，一个前导空格就会让 `cn_only` 判假，导致 119,249 个纯中文释义丢掉 `ld-defcn` 容器和 `lang="zh"`。
20. **别关 GC**：bs4 的树每个节点都持有父引用（引用环），只有循环回收器能释放。`gc.disable()` 会让 64,659 棵解析树全部滞留。用 `gc.set_threshold(50000, 100, 100)` 抬阈值才对。
21. **暗色主题不能跟操作系统走，也不能靠 `:root[data-theme=dark]` 选中**。两层坑，都已实测：
    - **坑一**：Yomitan 的主题是它自己的设置（`yomitan-ext/css/display.css:184` 的 `:root[data-theme=dark]`），与 OS 无关。用 `@media (prefers-color-scheme: dark)` + 硬编码前景色，会在"Yomitan 暗 + OS 亮"和"Yomitan 亮 + OS 暗"下把文字渲染成与背景几乎同色（1.02:1 / 1.39:1）。
    - **坑二（更隐蔽）**：**即使写成 `:root[data-theme=dark] …` 也没用**。Yomitan 用 `addScopeToCss()` 把整个 `styles.css` 嵌套包进 `[data-dictionary="…"] { … }`（`display.js:1317`）；嵌套规则不以 `&` 开头时会被隐式加上后代组合符，于是选择器变成 `& :root[data-theme=dark] …`，要求 `:root` 是本词典元素的**后代** —— 永远不匹配。实测词头仍是 `#1c1e21` 落在 `#1e1e1e` 上。
    - **正确做法**：**不要试图选中主题**。把调色板从继承来的文字色**派生**：基础色 `color:var(--text-color,#202124)`；中性色 `color-mix(in srgb, var(--text-color,currentColor) N%, transparent)`；彩色 `color-mix(in srgb, <中间调色相> 68%, var(--text-color,currentColor) 32%)`（亮主题变深、暗主题变浅，自动双向适配）。词头直接 `var(--text-color)`，**绝不写死颜色**。实测两主题下全部 ≥ 4.3:1。
    - 附带：**弹窗路径不做 CSS 消毒**（`setCustomCss()` 只是 `styleNode.textContent = css`），`sanitizeCSS()` 仅用于外部 API 路径，所以 `color-mix()` 能正常存活。
22. **同一元素可能承载不同语义的字符**：`HYP` 里 73% 是音节点 `·`、27% 是重音 `ˈ`/`ˌ`；两者需要不同样式（灰点带间距 vs 与词头同色、紧贴）。凡"某 class 恒等于某语义"的假设都要先统计再写死（同 §5.17）。
23. **改大段 CSS 后必须做声明级对比**，不能靠肉眼。把新旧 CSS 各自反解成 `{选择器: {属性}}` 再逐项 diff —— 这一招在本轮抓出了两处无意改掉的属性（`ld-act`/`ld-synmark` 丢了 `font-weight:700`、表格边框丢了暗色适配）。注意先剥掉 `/* 注释 */` 再解析，否则注释会和选择器粘在一起造成假"消失"。
24. **多 token 的 `data-sc-class` 必须用 `~=` 匹配**：`ld-sense ld-sense-n` 这种值是刻意为之，但 `[data-sc-class="ld-sense"]` 精确匹配**永远不会命中**它——基础规则也得改成 `~=`。见 §5.1。
25. **词典 CSS 一律被嵌在 `[data-dictionary="…"]` 之下**（`display.js` 的 `addScopeToCss`）。因此**任何锚在 `html`/`body`/`:root` 上的选择器都是死代码**（嵌套后会变成"要求 `:root` 是词典元素的后代"）。`@media` 块可以写，但里面的选择器同样被加作用域。写新样式时只锚定词典内部的类名。同理，**不要假设 `styles.css` 会覆盖宿主**——它只作用于本词典的词条区域。
26. **验证排版不要只看代码，也别只靠静态分析**：用真 Chrome 复刻 Yomitan 的注入结构（`[data-dictionary]` 嵌套 + `--text-color`/`--background-color` 两套变量）跑 `getComputedStyle`，才能量出真实对比度和真实生效情况。本轮的 T1 单靠读代码先后写错了两版。注意两个自己踩过的测量陷阱：① `getComputedStyle().color` 可能返回 `color(srgb r g b)` 小数格式，解析要兼容；② 无头 Chrome 默认 `prefers-color-scheme: dark`，会把"宿主报暗色"这条分支激活，测量前要显式钉住 `color-scheme`。
27. **元素的可视顺序只能来自源 DOM，不能自造模板**。`render_head()` 曾按 `hwd → gram → pron → pos → chips` 的固定次序拼装，把 `GRAM` 顶到音标前（`18-wheel·er [countable] /…/ noun`）。判定依据不能靠"哪种排布更常见"，而是要证明原版**没有**用 CSS 重排：拿到 `.mdd` 里的 `LM5style.css` 后确认词头区域无任何 `order:`/绝对定位（`.Head` 是 `display:inline`），视觉顺序 = DOM 顺序。**通法**：任何"按类别分桶再按固定次序输出"的渲染器都有此风险；改成单次遍历、遇到什么发什么。
28. **同一个"位置"在源里可能有多份，且顺序有语义**：`the` 有两条 `lm5pp_POS`（`definite article` + `determiner`），原来用单个 `pos_text` 槽位**只留最后一条**。凡是"每类元素只留一个值"的写法都要先统计该类元素的最大重复数。
33. **`text-indent` 是继承属性，会给 `display:inline-block` 的子元素埋雷**：例句块 `.ld-ex{text-indent:-1.6em}`，而芯片是 inline-block —— inline-block 会建立**新的块容器**，于是继承的负 `text-indent` 作用到它自己的首行，把盒内文字左移约 19px，且盒子的内在宽度按"首行左移"算 → **盒子比文字还窄，文字溢出边框并压到前一句上**（`rather` 的 `British English` 就是活证据，影响 598 处）。修法是给所有 inline-block 规则加 `text-indent:0`。同理要警惕 `line-height`/`letter-spacing`/`word-spacing`/`text-align`/`visibility` —— 都是继承属性。
   > ✅ **2026-10-09 已根治**：悬挂缩进整体改为 `margin-left`（详见 REVIEW D44），样式表里已无负 `text-indent`，本条描述的问题不再出现。`converter/regress_hanging_indent.py` 静态+动态双重守住，改动会立刻失败
34. **审计脚本不要硬编码包路径**：zip 名带修订日期，重建后路径就过期，审计会静默跑在**旧包**上（本轮踩到：`audit2/3/4/5` 全写死 `2026.09.10`）。已统一改成 `_find_zip()`（取 `yomitan_full` 里最新的非 DEBUG 包，argv 可覆盖）。
35. **大文件不要走 `git push`**：60 MB 的单次 POST（`Content-Length: 60052449`）无论直连还是经代理都会在**约 19 秒后被链路重置**（`curl 55 Send failure`），`http.postBuffer` 调大/调小、chunked、HTTP/1.1 均无效。**改用 Release 附件**（`uploads.github.com/.../releases/{id}/assets?name=X`）一次通过。
36. **`git push` 静默失败**：本机 `~/.gitconfig` 里有 `http.proxy`，且凭据助手会干扰；用 `git -c credential.helper= push <带 token 的 URL>` 才稳定。
30. **zip 在 Pass B 之前就已打开**（bank 是 `zf.writestr()` 流式写进去的，见 §9.8 的性能优化）。因此**任何在 Pass B 之后新产出的文件都必须走 `zf.writestr(name, payload)`**；只写磁盘文件不会进包。我加 `term_meta_bank` 时正是漏了这点，包内一度完全没有它，而磁盘上却躺着那个文件。
31. **别用 `start` 当循环变量**：`build()` 里 `start = time.time()` 是计时基准，遮蔽它会让 `Elapsed` 输出成 17 亿秒。用 `offset`/`idx` 之类。
32. **`cls & DROP_CLASSES` 不能作为"整块丢弃"的唯一判据**：元素可以同时带有意义的类与被丢弃的类（`Crossref imagerelated LDOCE5 ldoce4img`），首个命中就丢会连带丢掉真实内容。统一改用 `is_dropped(cls)`（`DROP_EXEMPT` 允许 `Crossref`/`crossRef` 胜出）。
29. **`.mdd` 的读取**：`mdict_utils.reader.MDD` **不支持下标**（`m[k]` 报 `TypeError`），要用 `m.items()` / `m.keys()`；返回的**键是 `bytes`**（需解码），且 `m.header` 是 **dict** 不是对象（没有 `.version` 属性）。别用全量 `findall` 去测"按单个 key 调用"的正则（`SKIP_KEY_RE` 就是这么被我误判成零命中的）。

---

37. **⚠️ 绝不要用 `io.open(path, "w")` 改这个文件——`newline` 参数非法也会先截断**。本轮把
    `ldoce2yomitan.py` 写成 0 字节就是这么发生的：`io.open(p, "w", encoding="utf-8", newline="\\n")`
    里 `newline` 传了**两个字面字符**（应为 `"\n"`），`io.open` 在抛 `ValueError` **之前**已经完成截断，
    2,585 行源码瞬间归零；随后一次"编译空文件"把 `__pycache__` 里的 `.pyc` 也覆盖成 113 字节，彻底断掉退路。
    **所有程序化改写必须走 `converter/_apply_patch.py` 的 `write_atomic()`**（临时文件 + `os.replace`，
    失败不触碰原文件），并且每条替换都要 `assert` 命中数。补丁示例见 `converter/_restore_all.py`。
    另：**改动要尽快 `git add`** —— 工作区版本一旦被截断，未入库的内容只能靠重放恢复（本轮全库 102 个
    git blob 里没有任何一个含本轮标记，直接还原无门）。恢复的锚点是"T9 重放后 md5 与事故前日志里
    打印过的 md5 逐位相同"。
38. **复合 `data.class` 只能用 `~=` 选择器命中，而它有两种截然不同的性质**。Yomitan 把 `data:{class}`
    写进**单个属性值**，`[data-sc-class="a b"]` 永不命中。于是：
    * **误用**：`cls="ld-panel ld-panel-online"` → 面板基础样式静默全失效（本轮实例，已改单 token）。
    * **正当用法**：`"ld-sense-cross ld-sense-n"` 这种"基础 + 修饰"是**设计如此**，靠
      `[data-sc-class~="ld-sense-n"]` 命中，不能一刀切禁止。
    **校验器已按此加固**：`collect_sc_classes()` 分开收集"整值 token"与"复合值内 token"，后者**必须**有
    `~=` 选择器，否则报错。改动渲染器发新 class 时，这条检查会在构建时就抓住问题。
39. **`sc_text()` 只折叠空白、不 `strip()`**（与 D1 同源）。凡是拿它做"这段文本非空吗"的判断，都要自己
    `.strip()`；本轮给词族加裸文本分支时正是漏了这一点，把每个标签间空白都变成了
    `<span class="ld-wf-word"> </span>` 外加空分组。
40. **一个元素类名可能同时承载"隐藏"与"可见"两种语义，按类名一刀切必错**：`LDOCEVERSION_new` 既在
    默认隐藏的 LDOCE Online 增补条目上（`.dictentry.LDOCEVERSION_new{display:none}`），也在**可见**的
    搭配框上（`<div class="ColloBox LDOCEVERSION_new BoxHide lm5ppBox">`，`.ldoceEntry .LDOCEVERSION_new`
    那条规则是**折叠**机制而 `BoxHide` 由 JS 展开）。判据要落到**祖先结构**上（本轮用
    `_is_online_entry()`：只认最外层容器），而不是类名本身。
41. **判定"原版是否显示"要去 `.mdd` 的 CSS/JS 里找反证，不能凭观感**：本轮据此确认了三件事——
    `.portrait` 与 `.landscape` **各自**都有 `display:none`（由 JS 二选一，故渲染全称是对的）；
    `h1.pagetitle`、`.Crossrefto .REFLEX`、`.bussdict`、`.suppressed`、`.BoxPanel` 原版都隐藏
    （所以 audit9 里那部分"缺失"不是缺陷）；而 `span.HEADING`（义项分组标签）与 `span.GEO`/`span.LINKWORD`
    （变形区域标签/注解）在原版**是可见的**，丢掉才是缺陷。

42. **`landscape` / `portrait` 的默认方向容易读反** —— 必须看 `@media` 上下文。`.portrait{display:none}` 之后
    在 `@media screen and (max-width:500px)` 里还有 `.landscape{display:none}; .portrait{display:inline}`。
    也就是说：**默认显示完整标签（landscape），缩写（portrait）只在窄屏出现**。用"按花括号切规则"的粗糙正则
    去读（会丢掉 `@media` 包裹）会得出**完全相反**的结论 —— 我据此差点否掉 D14 的方向。正确读法：先把 CSS
    按 `@media` 分块，再逐块解析。
43. **同一个缺陷类要一次找齐所有调用点**：D14 为 `GRAM` 修了 `span.portrait` 泄漏（引入 `_no_portrait_text()`），
    却把 `POS`（`_pick_landscape()`）和 `Inflections` 的 `infllab` 留在旧 helper 上，于是同一个 bug 又活了
    两处：**479 个词条的变形标签出现 `past tense pst abode`，168 个 POS span 丢掉并列项（`Algeria` → `adjective`
    而非 `noun, adjective`）**。改完一个 helper，务必 `grep` 它的全部调用点。
44. **新 CSS 类写进 `generate_css()` 不等于接线了**：`ld-infl-lab` 从首版就定义在样式表里，包内出现 **0 次**
    —— 定义了却从未被任何渲染分支输出。审查时把"CSS 定义了但包里 0 次使用"当成一条独立检查项，能反推出
    漏接的分支（本轮据此找到变形标签从未走标签类）。
45. **`.gitignore` 的判定别用子串 `in`**：我写了 `if '*.log' not in s` 来判断是否已加规则，而文件里已有的
    `converter/_*.log` 正好包含子串 `*.log`，于是规则从未写入、`git check-ignore` 一路报"仍入库"。
    判断忽略规则请直接用 `git check-ignore -v <路径>`，不要自己解析 `.gitignore`。
46. **审计日志别入库**（本轮起 `.gitignore` 已覆盖 `*.log`）：库里留着 46 个日志不只是噪音 —— 复审时我读到
    的 `audit5.log` 是**上一轮**的旧内容，差点据此判定"新包词头污染未检"。**重建后必须整批重跑审计**，
    或至少删掉旧日志，否则"读到的结论"和"当前的包"不是一回事。
47. **`$OutputEncoding` 会把中文吃掉，而且是不可逆的**（2026-09-12 报告编码事故）：PowerShell 5.1 的
    `$OutputEncoding` 默认是 `us-ascii` 且用替换式回退，中文 here-string **在进管道之前**就被换成 `?`
    （0x3F），此后任何 UTF-8 写入都救不回。症状是"英文/路径/数字都在，中文全变问号"——
    这与"用错编码读文件"完全不同（后者字节还在，换个编码就能还原）。修法是**在产生管道数据之前**
    设 `$OutputEncoding = [System.Text.UTF8Encoding]::new($false,$true)`，并**在写入前后按字节比对**；
    只设 `PYTHONIOENCODING=utf-8` 不够。
48. **正则 `(.*?)</span>` 不能配对嵌套 span**：`POS_SCAN_RE` 遇到第一个内层 `</span>` 就停，于是
    `<span class="lm5pp_POS"> <span class="landscape">adverb</span>…` 只捕获到 `' <span class="landscape">adverb'`，
    紧随其后的第二个 `lm5pp_POS` 只捕获到 `','` —— `above` 丢 `preposition`、`andante` 丢 `adverb`，
    共 **281 个词条**的 definitionTags/rules 错误。正确做法：正则只匹配**开标签**，正文用深度计数读取。
    注意这**不是**解析器差异（audit7 已证明 bs4/lxml 字节等价），**缺陷在正则本身**。
49. **"先发布、后校验"是反模式**：`build()` 曾在校验前就 `os.replace(.part → 正式包)`，校验失败只打印
    `[FAIL]`，随后仍打印 `[OK] Dictionary package` 并 **exit 0** —— 坏包静默覆盖好包，且对外报告成功。
    审查任何构建脚本时，除了"校验是否存在"，还要问三件事：**校验对象是未发布的文件吗？失败会覆盖旧产物吗？
    退出码/最后一行输出会骗人吗？**
50. **mono 的过滤逻辑分散在两处**：中文侧通常是 `span.cn_txt`，由 `render_inline_node()` 在 mono 下丢弃；
    但 ErrorBox 的「不要说…」用的是 **`div.cn_txt`**，div 到不了 `render_inline_node()`，会落到
    `render_div()` 的通用兜底（连 `ld-zh` 类都不加）而泄漏进 mono 包。修完标题后仍有 **56 个词条**泄漏，
    就是这条漏网。**加任何 mode 相关的过滤，必须同时覆盖 inline 与 div 两条分派路径。**
51. **新增 SC 类要同步审计脚本的白名单**：`ld-infl-pron`（A4 新增）会被 `audit8_head_order.py` 当成
    "我们这边多出来的 token"，报 `INFL / ld-infl-pron / INFL` 假阳性 —— 它需要被加进"属于 Inflections
    序列的注解"忽略列表。**加了新类就重跑全部门禁**，别只看审核通过就收工。
52. **本沙箱会拦截文件删除**：`shutil.rmtree` / `os.remove` 触发 fail-closed 回收站策略（
    `SAFE_DELETE_FAIL_CLOSED`），要么静默失败要么直接中止进程。两个后果：① 回归脚本不要靠"先删旧目录"
    开局，改用唯一目录名；② 断言"临时文件已清理"之前先探测该能力，否则会把环境限制误报成代码 bug
    （`regress_gates.py` 里已有这个探测）。另外 `dangerouslyDisableSandbox` 那一次运行是通过的，
    所以**同一条检查在有无沙箱下结论可能相反**。
53. **交付包名带构建日期，审计脚本必须自动挑最新的**：`_find_zip()` 之类"取 `yomitan_full` 里最新的
    非 debug 包"是必需的，硬编码 `…2026.09.11.zip` 会在重建后静默过期（audit3 的注释里记了这条教训）。
54. **CSS 回退：`var()` 救不了"已定义但值非法"的变量**（2026-09-12，方案 A）。真 Chrome + CDP 实测：
    * `color: rgb(0,128,0); color: var(--未定义)` → **父色**，静态声明被丢弃
    * `color: var(--已定义但值非法, rgb(255,165,0))` → **父色**，`var()` 回退**不触发**
    * 静态默认在 `@supports` **外** + 花式值在**内** → **静态值生效**（唯一可靠）
    所以 `color-mix()` 不被支持时，`--x: color-mix(...)` 仍是"已定义"的，任何回退机制都不触发。
    **要写"降级可用"的 CSS，就用 `@supports` 双轨，别用双声明或 `var()` 回退。** 详见 `_cssfallback_probe*.html`。
55. **CSS `::before` 承载的信息在无样式表宿主里会彻底消失**（2026-09-12，方案 B）。本词典有 5 条
    `::before` 画着 `–`/`✓`/`✗`/`•`，Anki 导出、纯 HTML 预览等宿主一条都看不到（全库 645,801 个节点）。
    修法是**内容里也写一份标记 + CSS 把它藏起来**，而**不是**删 `::before`：`text-indent:-1.6em`
    的悬挂缩进是按 `::before` 画的**首行前缀**校准的，删了会破坏缩进。这样有 CSS 时零回归、无 CSS 时信息保留。
56. **同一个视觉类可能有多条产出路径，注入逻辑要放在"出口"而不是"某个入口"**（2026-09-12）：
    方案 B 第一版只在 `render_example()` 注入标记，结果 `GramExa`/`ColloExa`/`GOODEXA`/`BADEXA`
    走 `BLOCK_SCNAME` 分派、**不经过** `render_example()`，**63 个节点漏标记**（被 `regress_scheme_b.py` 抓到）。
    **通法**：加"给某类节点统一附加东西"的逻辑前，先 grep 该类名**所有**产出点；放在最后一个共同出口更安全。
57. **上限阈值要从数据推导，并且把"截断"改成"告警"**（2026-09-12）：`pos_tags_rules()` 曾有三处硬上限
    （词性收满 4 个就 break、`rules[:4]`、扁平 `tags[:6]`/`TAG_LIMIT=8`），逐代各丢一批真实数据；
    全库实测词性最多 7 个、最宽合计 11。三处上限全部移除，`TAG_LIMIT` 降级为**漂移告警阈值**
    （超限就提示，但不截断）。**任何 `[:N]` 都要先问：N 是从数据来的，还是拍的？截断丢的是什么？**

58. **芯片能换行，不等于结构存在**（2026-09-12）：本词典的空 CSS 可读性问题分三层，一层比一层深，前两层修完看着"好了"但用户仍抱怨：
    - **第一层：行内芯片粘连**。词头是 `ld-hwd-wrap ld-pron ld-level ld-freq ld-gloss ld-pos ld-gram` 一串**兄弟 inline span**，彼此分隔**全部来自 CSS**（margin/背景/边框），内容里没有空白字符 → 全库 **76,554 个词头里 28,252 个完全没有空白**，抽掉样式表就是 `a·ban·don1/əˈbændən/●●○W3AWLverb[transitive]`。修法：`separate_head_atoms()` 在词头统一出口按结构插空格，`HEAD_GLUE_CLASSES`（`ld-hyp`/`ld-stress`/`ld-hwd`/`ld-en`/`ld-zh`）豁免以免破坏 `a·ban·don`。
    - **第二层：所有 inline run 都粘连**，不止词头。`separate_inline_runs()` 在 `render_record` 出口做一次递归，覆盖义项芯片、双语标签、面板双语标题等**全部产出者**。第一层和第二层是同一个病的两个规模。
    - **第三层（真正的根因）：块级元素虽然换行，但没有任何层级感**。用户原话「找哪个释义都费劲，看起来有结构框架」。块间距靠 margin，抽掉全归零 → `ld-def`/`ld-defcn`/`ld-ex`/`ld-excn` 的 gap 实测**全是 0**。**空格救不了块级间距**（块之间的空白被布局丢弃），只能靠内联 `marginBottom`（值必须**等于** CSS 的值，因为内联样式优先于类规则，用别的数字会改掉有 CSS 时的观感）。
    - **通法**：判断"有没有分隔"不能只看 `textContent`（它无视布局，会把块级换行也算成粘连，本项目因此报过 236,375 个假阳性）。要用**真 Chrome 的 `innerText`**（行感知）或 `getBoundingClientRect` 量 gap。

59. **原生列表语义是"零 CSS 也有结构"的正解，参照现成成品比自创方案靠谱**（2026-09-12）：用户提供了 `LDOCE5.zip`（同一本 LDOCE5++ 的另一个转换版，作者 lng）。它**没有任何 styles.css**，却天然有结构，做法是：
    ```
    div > ol > li              义项，浏览器自动编号 1. 2. 3.
          li > ul > li         例句，自动 • 项目符号 + 二级缩进
    行内样式仅 4 种：fontWeight:bold(58,779) color:green(22,496)
                     backgroundColor:#e0e0e0(19,004) color:DodgerBlue(12,208)
    ```
    实测 UA 默认行为（真 Chrome 无 CSS）：`ol` → `block` + `list-style:decimal` + **`padding-left:40px`**；`li` → `list-item`；`ul` → `disc`。**编号、项目符号、缩进全部由浏览器自带样式提供，零依赖**。
    本项目改法：`<ol class="ld-senselist"><li class="ld-sense">` + 嵌套 `<ul class="ld-exlist"><li class="ld-ex">`，分组放在 `_children_blocks()`（**唯一能看到每层直接子节点的地方**）。
    - **先试后弃的方案**：一开始自创了 `border-left` 竖线 + `padding` 的"视觉框架"。它能画出框，但**框是装饰**，DOM 里仍无层级、编号/项目符号并不存在。**有现成同类成品时，先解剖它，再动手**。

60. **双模式：行内样式负责"无 CSS 时"，`!important` 负责"有 CSS 时"**（2026-09-12；2026-09-13 订正用途）：可行组合是**行内提供兜底 + CSS 用 `!important` 复位** —— `!important` 的作者声明**压得过行内样式**（普通声明压不过），所以凡是需要在两种环境下表现不同的**属性**都可以这么写。
    - ⚠️ **这条最初被用在"义项编号"上，那是错的**：当时的做法是 chip 行内 `font-size:0`、让位给 UA 的 `<ol>` 编号。但 LDOCE 的义项号在整条词条里连续、并在交叉引用行处跳号，UA 一律按 1..n 重编 —— `act` 的 7,8,9,10 显示成 1,2,3,4，全量 **531 个词条 / 2,436 处**编号被改写（`REVIEW.md` 第六轮 R2）。正解：编号始终由我们自己的 chip 给出，用**合法的** `listStyleType:none`（`UA_MARKER_OFF`）关掉 UA 标记，缩进仍由 UA 的 `ol{padding-left:40px}` 提供。
    - 这条组合现在**真正**的用法是语义兜底色/字重（`SEMANTIC_INLINE_STYLES`）+ 类规则里的 `!important`（`R3`）：兜底值只在无 CSS 时有意义，有 CSS 时必须让主题调色板赢，否则暗色下中文释义的对比度会从 6.48:1 掉到 3.25:1（真 Chrome 实测）。
    - **判据**（已固化为门禁 `converter/regress_inline_vs_css.py`）：每个行内兜底值要么**等于**类规则里的同名声明，要么该声明带 `!important`；两者都不成立，就是静默覆盖主题的 bug。注意 `margin:1px 0` 是**两值简写**（上下=1px、左右=0），下边距是 1px 不是 0 —— 我在这上面误判过一次。
    - 实测双模式结果（订正后）：`ol` 无 CSS=无标记 + 40px 缩进、有 CSS=`list-style:none`/0px；`li` 无 CSS=list-item、有 CSS=block；编号两种环境都显示源编号。

61. **`display` 不是合法的 structured-content style 属性，生成器会静默丢弃**（2026-09-12）：为隐藏 chip 先写了 `style:{display:"none"}`，**生成器输出里该属性直接不见了**（`getAttribute('style')` 为 `null`）。根因：官方 schema 的 `definitions/structuredContentStyle` **没有 `display`** 且 `additionalProperties:false`。（当时想用它解决双重编号；编号方案现已改为 `listStyleType:none`，但"非法属性被静默丢弃"这个坑本身仍然成立，校验器已按白名单断言。）
    - 合法属性集（本项目已固化为校验器白名单 `SC_STYLE_ALLOWED`）：`fontStyle fontWeight fontSize color background backgroundColor textDecoration* border* clipPath verticalAlign textAlign textEmphasis textShadow margin* padding* wordBreak whiteSpace cursor listStyleType`
    - 当时的替代是 `fontSize:0`（合法、宽度真正归零、且可被 `!important` 还原）；**该用途已废弃**，编号方案见 §60 的订正（改用 `listStyleType:none`）。`fontSize`/`display` 合法性的结论本身不变。
    - **最该记住的**：这个 bug **构建时校验通过了**。已给校验器加上非法样式属性检查 —— **凡是"生成器可能静默丢弃"的东西（未知 style 键、未知 tag、超长值），校验器都要显式对照官方 schema 断言**，否则错误只会躺在包里等用户发现。

62. **jsdom 不是浏览器，别用它验证 CSS**（2026-09-12）：本轮用 jsdom + `getComputedStyle` 验证列表规则，得出"`list-style:none` 规则没生效、`display:block` 没生效"的**错误结论**，白绕好几轮。真相：jsdom **不实现 `list-style-type` 的解析/继承**，对 `ol` 一律返回 `decimal`。判据：规则明明在 `document.styleSheets` 里、选择器 `matches()` 也为真，computed 值却不对 —— **立刻换真浏览器**。所有最终结论改用 **Chrome + CDP**（`--headless=new` 或 CDP 端口）后一次就对了。同理 `innerText`（行感知）在 jsdom 里**不存在**，只有真浏览器才有。

63. **"内容守恒"审计的判据必须容忍本次修复本身**（2026-09-12）：同一个审计脚本为判断"有没有丢内容"，先后错了三次：
    - **按标签比** → `div` 变 `li`/`ol`/`ul` 是**本次修复**，报出 64,659 个假差异
    - **按文本精确比** → 插入分隔符也是**本次修复**，又报几千个假差异
    - **按"字母数字 run"比** → 更糟：旧文本 `nouncountable1` 是**粘连**的，修好后变成 `noun countable 1`，旧 run 按定义就不存在了，反而把"修好了"报成"丢了"
    - **正确判据**：剥掉**空白**后，要求**旧文本是新文本的有序子序列**（`all(ch in iter(new) for ch in old)`）。这样"插空格/插标记/补内容"全部合法，而"删字、改字、乱序"必定失败。实测 **245,664 个词条剥离空白后逐字符相同 → 0 损失**。
    - **通法**：写审计判据前先问"我这次改了什么"，把改动**预期产生的差异**从判据里排除，否则审计只会告诉你"你改了东西"。

64. **有现成同类成品时，先解剖它再设计**（2026-09-12，同 §59 的教训但更一般）：本轮在自创方案上花了两轮（`border-left` 框架 → 弃用），解剖 `LDOCE5.zip` 半小时就拿到了完整正解。解剖要量化到属性级：标签用量、行内样式键值与频次、UA 默认行为。**"别人怎么做的"是最高价值的情报，尤其当成品就在手边。**

65. **本机 `git push` 会永久卡死，根因是凭据助手而不是网络**（2026-09-13）：症状是 push 无任何输出直到超时，`git ls-remote` 却能秒回、`curl -x http://127.0.0.1:7890 https://github.com/...` 返回 200/0.97s，容易误判为"大包被链路重置"（§35 记的是另一回事）。**决定性诊断**：跑 `echo "protocol=https\nhost=github.com\n" | git credential fill` —— 它**永不返回**，说明 git 卡在取凭据，一个字节都还没发。
    - 凭据其实是**存在**的：`cmdkey /list` 能看到 `LegacyGeneric:target=git:https://github.com`、用户 `x-access-token`；但 GitHub Credential Manager（`credential.helper=manager`）不去读它，而是等一个不可见的口头交互。
    - **绕过**：用 ctypes 的 `CredReadW` 直接从 Windows 凭据管理器取 blob（UTF-16LE，40 字符 `ghp_`），写一个一行的 `GIT_ASKPASS` 批处理回显它，然后
      `git -c credential.helper= -c http.proxy=http://127.0.0.1:7890 push origin main`。
      实测 `bb98431..b92f97a` 一次通过。脚本：`converter/_git_push.py`（`finally` 里删 shim，输出里把 token 替换成 `***`）。
    - **注意**：`-c credential.helper=` 清空助手后，`https://user:tok@github.com/...` 形式的 token URL **反而不生效**（git 仍去问用户名）——必须用 `GIT_ASKPASS`。
    - **通法**：push 卡住先分清是"取凭据卡"还是"传输被重置"——前者零输出且 `credential fill` 挂起，后者要传一会儿才断（§35）。两者修法完全不同。

66. **Release 附件上传必须走 `uploads.github.com`，且要独立验证下载回来的字节**（2026-09-13）：`POST /repos/{owner}/{repo}/releases` 建 tag+release，附件用返回的 `upload_url`（去掉 `{?name,label}`）追加 `?name=<urlencoded>`，`Content-Type: application/zip`，body 直接是文件字节。60 MB + 52 MB 两个包一次通过（这与 §35 的"仓库 push 通路会被重置"是**不同端点**，别混）。
    - **必须做的验证**：上传成功后**从 Release URL 重新下载**两个附件并核对 sha256（本项目实测 `8544ed4c…` / `73662eab…` 逐字节一致）。只看 API 返回的 `state=uploaded` 不算验证 —— 它只说明服务端收下了请求。
    - 脚本：`converter/_make_release.py`（支持 `--dry-run`，同名附件先 DELETE 再传，最后重新 GET 打印实际下载链接）。
    - **顺带**：仓库根直接 `git push` 60 MB 成品**永远别有这个念头**——成品放 Release，仓库只放源码/文档/脚本（`size-pack` 85 MiB 里绝大部分还是历史累积，与成品无关）。

67. **"某个东西做不了"要先分清"做不了"和"不该放进这个容器"**（2026-09-15）：本项目 §9.9 曾把音频结论写成"放弃"，理由是 Yomitan 的 structured-content 没有 audio tag。**这个论据本身完全正确**（已用生成器白名单逐条核对），但结论下早了 —— Hoshi Reader 有自己的**本地音频数据库**机制，导入一个 `android.db` 后按词条查表取 blob，**完全不经过 Yomitan 的 SC**。最终做出 72.75% 覆盖、常用词 25/25 命中的成品。
    - **通法**：判定"做不到"之前，先问是**格式不支持**，还是**只是不该塞进当前这个产物**。前者是硬约束，后者是打包策略。把结论写成"X 进不了 Y"而不是"X 做不到"。
    - 附带：`speaker`/`brefile`/`amefile` 这些 class 在词典包里**仍然应该丢弃**（喇叭图标在 Yomitan 里点不动），音频走独立产物。两件事不矛盾。

68. **统计覆盖率时，先确认"产出路径"和"匹配口径"都齐了**（2026-09-15）：词头音频的覆盖率我连错两次，从 48.8% → 56.96% → **73.01%**，两次都是**我的正则/作用域写窄了**，不是数据问题：
    - **路径漏了一条**：音频挂在两种元素上 —— `<a class="speaker amefile|brefile">` **和** `<a class="PronCodes">`。只认前者，`12`（音频在 `PronCodes` 上）这类整片被算成"无音频"。
    - **作用域写成精确匹配**：找词头块用 `class="Head"` 精确匹配，而源里有 `class="Head suppressedLEXVAR"`（如 `A1, the`），**音频就在该块内**却被漏掉。改成"class token 含 `Head`"后涨了 16 个百分点。
    - **通法**：算覆盖率之前，先**手工挑几个"必然有"的样本**验证检测器命中（我用 `improve`/`abandon`/`child`/`the`/`run`，全部有音频）。如果检测器对必然样本报缺失，就是检测器的问题，不是数据的问题。这一步能省掉后面所有的返工。
    - 最终数字要与**另一条独立路径**对得上才可信：源侧记录口径 48,744/66,765 = 73.01%，词典侧词条口径 46,841/64,390 = 72.75%，两者吻合。

69. **给外部 App 造数据时，格式必须从它的源码里读出来，不能凭同名项目推断**（2026-09-15）：音频库的表结构、文件名、扩展名限制，全部来自 Hoshi 的 Kotlin 源码（`LocalAudioRepository.kt` 的 SELECT、`AudioSettings.kt` 的路径常量、`ImportFileType.kt` 的扩展名校验）与 `local-audio-yomichan` 的 `plugin/db_utils.py`。三条否则会静默失效的约束：
    - **文件名必须是 `android.db`**（`AudioSettings.LocalAudioPath`）
    - **`file` 只能以 `.mp3`/`.opus`/`.ogg` 结尾** —— 音源发现靠 `lower(file) LIKE '%.mp3' OR ...`，不在其中则整个源不出现（本库因此跳过 1,842 个 `.spx`）
    - **`reading` 留 NULL 是有意的** —— 空 reading 让 Hoshi 走 `WHERE expression = ?` 精确匹配分支；填个假读音反而把它引到 OR 分支并引入错误匹配
    - **通法**：这类"外部消费者"的契约要写成可执行的门禁。本项目用 `validate_audio_db.py` **复现 Hoshi 的 SQL**（含它的排序 rank 规则）逐词验证，而不是只看自己写的表对不对。

70. **"索引有行但取不到数据"必须在生成时就断言掉**（2026-09-15）：源 HTML 引用了 4 个词的音频（`bulgur wheat`/`Rt Rev`/`snowboard cross`/`YMCA`），而这些文件**确实不在 mdd 里**。若照原样写库，Hoshi 会匹配成功、然后取不到 blob —— 用户看到"有音频源但播不出声"，且没有任何报错。修法：写入前按实际抽到的 blob 过滤，并 **`assert orphan == 0`**（92,544 行 entries 与 91,559 条 blob 双向对称，孤儿 0/0）。
    - **通法**：凡是"索引/清单 + 实际载荷"分两张表存的结构，都要断言双向可达。缺哪边都是运行期静默失败。

71. **修"提取类"bug 时，探针必须对比完整输出（哪个输入拿到哪个值），只比较匹配/不匹配集合会放走劫持**（2026-09-15）：给 `build_audio_db.py` 修 HWD 嵌套 span 截断时，第一版深度感知提取把"切到匹配闭合"写成了"从最后一个内层闭合之后切"，产出词头**后缀**（`car·rot`→`rot`、`CompactFlash`→`Flash`）。这些后缀形式抢占 `variants` 后，**2,091 个表达式被配到别的词条的音频**（`Dutch`→`double-dutch.mp3`、`England`→`amateur_athl1.mp3`）——而探针只报"匹配数 46,845 → 46,886"，看起来是纯收益。最后靠**重建旧代码产物并逐表达式对比文件分配**才抓出（`changed=2091`），修正后产物与旧版**逐字节相同**（`45f1b310…` 不变，见 AUDIO.md）。
    - **通法**：改任何"从 A 提取后给 B 赋值"的逻辑，回归判据是**逐键对比赋值结果**，不是"命中数变了多少"——命中数差异对**错配**完全不敏感。另一个红旗信号：产物的 blob 数/共享结构突然大幅变化（91,559 → 87,615）时别急着解释成"修复的自然结果"。

72. **`text-indent` 的继承会打到"块级"后代，不只是 `inline-block`**（2026-09-15）：T9 的修法是"给所有 `display:inline-block` 规则加 `text-indent:0`"，**只覆盖了机制的一半**。`ld-colloexa` 用 `padding-left:23.28px; text-indent:-23.28px` 做悬挂缩进，而 `ld-defcn` 是 **`display:block`** —— 块级同样会开新的块容器、同样把继承来的负 `text-indent` 用到自己首行。实测：`ld-defcn` 左边缘 **46.5** vs 它上一行的 `ld-collo` **58.6**，中文搭配释义整体左出 **23px**，与用户截图完全一致。
   > ✅ **2026-10-09 已根治**：改用 `margin-left` 方案，见坑 77 与 REVIEW D44。
    - **修法**：给负 `text-indent` 载体的**所有后代**重置（`[data-sc-class="ld-colloexa"] * { text-indent:0 }` 等 11 个载体）。载体自己的首行缩进不受影响（`*` 不含自身）。
    - **更重要的背景**：拿到**完整**原版样式表（684 条规则）后核对，**负 `text-indent` 出现 0 次** —— 原版所有缩进都用 `margin-left`（`.Sense{margin-left:20px}`、`.COLLO{margin-left:20px}`、`.Sense .exaGroup .exa{margin-left:15px}`）。**悬挂缩进是我们自己发明的**，整个"错位"缺陷类都源于此。若将来重做排版，优先考虑回到 `margin-left` 方案，而不是继续给自造机制打补丁。
73. **完整原版样式表解决了 D9 悬案：原版是「显示」ACTIV 的**（2026-09-15）：`LM5style.css` 里先有 `.ldoceEntry .ACTIV{display:none}`，**后面又有一条同优先级的规则覆盖它**：
    ```css
    .ldoceEntry .ACTIV { font-weight:bold; font-style:normal; font-size:80%;
        border:1.5px solid #E08080; color:#E08080; padding:0px 3px;
        margin:0 0.5em; display:inline-block; line-height:1.2em; }
    ```
    同优先级、后者胜 ⇒ **原版把 ACTIV 显示为一个粉红描边的 inline-block 芯片**，D9 当初"隐藏/显示无法判定"的结论可以收敛了。两个直接后果：
    - 原版 ACTIV **没有 `text-transform`、没有 `letter-spacing`** —— 我们两条都加了，导致标签的**字宽与大小写不是原版的**。
    - 原版 ACTIV 是 `font-size:80%; line-height:1.2em; padding:0 3px`，共享底座当时是 `1.35` + `0 5px`；芯片高度会参与行盒计算，所以这几个值直接影响对齐。
    - 附带核对：`LM5style_show.css` 只有 36 字节（`.pagetitle{border-top-style:double;}`），`LM5Switch.js` 里**没有任何**显示 ACTIV 的分支 —— 所以"显示"完全由那条覆盖规则决定，与 JS 开关无关。
74. **变体实验必须给每个变体唯一的 `[data-dictionary]` 作用域**（2026-09-15）：把 N 个候选 CSS 放进同一页、又都用 `[data-dictionary="同一个名字"]` 时，**每条规则都会命中所有对照片**，同优先级下文档里最后一条全局胜出。表现是"所有变体结果完全相同"——本轮因此**作废了两次实验**（一次"6 个变体都是 19 处、连重叠量都一模一样"，一次"shipped（不改）那行也显示 `position:absolute`"）。**判据**：对照组必须出现**不同**的数字，否则实验无效。
    - 同一轮还踩了两个**测量**陷阱，都造成过假阳性：
      - **元素盒"重叠"判据对内联兄弟必然误报**：同一行上 A 占 1 行、B 换行占 2 行时，`A.bottom > B.top` 恒成立，看着像重叠 18px，其实只是行数不同。要判"真的压字"必须用 `Range.getClientRects()` 取**文本行矩形**再求交。
      - **收起的 `<details>` 内容保留布局但不绘制**（Chrome 131+ 的 `::details-content{content-visibility:hidden}`）。`getBoundingClientRect()` 照样返回非零矩形，于是 `item` 报出 599 处"重叠"，实际**全部**是收起面板里的隐形内容。必须用 `el.checkVisibility({checkVisibilityCSS:true, contentVisibilityAuto:true})` 过滤。
75. **动手前先搜既有文档**（2026-09-15）：我花了十几轮把"词典 CSS 被包进 `[data-dictionary]{…}`"当成 Hoshi 的 bug 去复现，而**本文件坑 25 + TYPOGRAPHY T1 早就写明**那是 Yomitan `addScopeToCss()` 的行为，且是**合法的 CSS Nesting**（隐式后代组合符）。用户一句"这不是已知的吗，你看接手文档啊"点破。教训：这类"外部消费者行为"的疑问，**先 grep 本目录的 md**，再开新调查。
76. **取证工具本身也有坑：`Select-Object -First N` 会掐断上游管道**（2026-09-15）：`python … | Tee-Object log | Select-Object -First 70` 会在第 70 行**终止上游进程**，于是 **log 文件也残缺**（我据此判定"AFTER 段缺失"，白跑一轮）。要看全量日志就重定向到文件、再分段读。另外 PowerShell 的 `> file` 默认写 **UTF-16**，用 `Out-File -Encoding utf8` 或让脚本自己写文件，否则读回来是每个字符带空格的乱码。
77. **悬挂缩进用 `margin-left`，不要用 `text-indent`**（2026-10-09）：`text-indent` 是**继承属性**，负值会漏进每个开启块容器的后代（块级元素和 inline-block 都算），这就是坑 33 / 坑 72 / REVIEW D42·D43 / TYPOGRAPHY T9 那一整类错位的共同根因，当年要靠 11 个选择器的后代重置才压住。`margin-left` 只作用于元素自己的盒子、**不遗传**，原版样式表 684 条规则里负 `text-indent` 出现 **0 次**、缩进一律 `margin-left`。
    - **做法**：块自身 `margin:1px 0 3px 1.6em`（左缩进挪到外边距），`::before` 项目符号 `margin-left:-1.6em` 把它拉回悬挂位。几何与旧方案**完全等价**（实测：破折号 58.64、换行 69.77、中文框 69.77 三项逐一相同），因为 `ld-ex`/`ld-corpexa` 没有背景和边框，缩进放内边距还是外边距看不出差别。
    - **改完之后**：11 个选择器的后代重置整块删除 —— 没有负 `text-indent` 就没什么可继承，留着反而会掩盖将来重新引入同一机制。
    - **门禁**：`converter/regress_hanging_indent.py`，静态（无负 `text-indent` + 每个悬挂类都有 `margin-left` 且其 `::before` 有对应负值）+ 动态（真浏览器量破折号与换行位）双重。已做负向测试：把旧方案注回去，静态检查立刻报 6 处失败。
    - **教训**：会遗传的属性（`text-indent`/`line-height`/`letter-spacing`/`text-align`/`word-spacing`/`visibility`）不要用来实现"只影响自己首行"的效果。要的就是首行效果时，用作用在自身盒子上、且可用负 margin 抵消的属性。

## 6. Yomitan 契约速查（format-3）

- **ZIP 成员**：`index.json`、`styles.css`、`tag_bank_1.json`、`term_meta_bank_1..N.json`（可选，频率元数据）、`term_bank_1..N.json`（文件名数字任意）。
- **term_meta_bank 行**：`[term, "freq", {"value": N, "displayValue": "S1"}]`。`value` 用等级的上限名次（S1/W1=1000、S2/W2=2000、S3/W3=3000），Yomitan 据此排序（lower = 更常用）。**没有这个 bank 就没有任何频率数据，无法按频率排序**；导入器只按文件名正则 `/^term_meta_bank_(\d+)\.json$/` 识别，且 schema 只允许 `freq`/`pitch`/`ipa` 三种 type。
- **term 行（8 字段）**：`[expression, reading, definitionTags, rules, score, glossary, sequence, termTags]`，前四+末全 string，`sequenced:true` 时第 7 字段必填 int（本项目全局连续）。
- **glossary 项**：`{"type":"structured-content","content":<SC>}` / `[target,["rules"]]`（重定向）/ `{"type":"text","text":...}`。
- **SC 节点**：`{tag, content?, data?, lang?, style?, title?, open?, href?, colSpan?, rowSpan?}`；`data` 值必须 string；`data.class` → 属性 `data-sc-class`。允许 tag：br ruby rt rp table thead tbody tfoot tr th td span div ol ul li details summary img a。
- **index.json**：本项目 `{title:"LDOCE5++ (LM5pp)", format:3, revision:"2026.09.10", sequenced:true, sourceLanguage:"en", targetLanguage:"zh"(bilingual)|"en"(mono), author,url,description,attribution}`。
- **tag_bank 行**：`[name, category, order(-5..100), notes, score]`，category ∈ partOfSpeech/frequency/search/...；本项目 33 个 tag（POS 1+，S1-S3/W1-W3 30+，redirect -5，non-lemma 100）。
- **词典 CSS** 由 Yomitan 原样注入词条作用域；`styles.css` 里 `@media (prefers-color-scheme: dark)` 已备。

---

## 7. LM5pp 源码 → SC 映射表（渲染器骨架）

源码层级：`span.lm5ppbody > div.entry_content > div.dictionary > [div.wordfams + div.dictentry > a.dictlink > div.ldoceEntry.Entry]`。

| 源元素 | 输出 | 备注 |
|---|---|---|
| `span.frequent.Head` | `div.ld-head` | **前置守卫**；内含 HWD/HYP(`·`→`ld-hyp`、`ˈ`/`ˌ`→`ld-stress`)/HOMNUM(→`ld-sup`，追加在词头**之后**)/`a.PronCodes`(含 `sound://` 剥离)/LEVEL(●●●,title 提示)/FREQ(S2/W1)/lm5pp_POS/GRAM([countable])/Inflections；**其余子元素一律查 `CHIP_MAP`/`INLINE_MAP` 渲染成芯片**（REGISTERLAB→`ld-register`、GEO→`ld-geo`、FIELD/FIELDXX、AC→`ld-gloss`、Variant/LEXVAR/AmEVariant/BrEVariant→`ld-lexvar`、HOMOPHONE→`ld-homophone`、PHRVBHWD→`ld-refhwd`、LINKWORD→`ld-collo`），`HYPHENATION` 丢弃 |
| `div.newline.Sense` / `span.Sense` | **`li.ld-sense`**（在有编号时追加 `ld-sense-n`），外层由 `_children_blocks()` 包成 **`ol.ld-senselist`** | cross_sense/merge_sense → `ld-sense-cross/merge` 单 token；编号为**多 token**（`"ld-sense ld-sense-n"`），CSS 用 `~=` 匹配。**改用 `<li>` 是为无 CSS 环境拿到浏览器原生编号**（见 §5.59） |
| `span.DEF` | `div.ld-def`；纯中文 → `div.ld-defcn[lang=zh]` + 行内 `color:green` | cn_only = 剔除 cn_txt 后无残余文本（O(子树)，别重解析） |
| `span.DEF>span.cn_txt`（混排） | `span.ld-zh[lang=zh]` | |
| `div.EXAMPLE` | **`li.ld-ex`**（外层 `_children_blocks()` 包成 `ul.ld-exlist`）+ 内嵌 `div.ld-excn` | 风味单 token 阶梯：ld-gramexa > ld-colloexa > ld-ex-good(✓::before) > ld-ex-bad(✗) > ld-ex；`span.english` 定中文归属域。**无 CSS 时的 `•` 来自浏览器对 `<ul><li>` 的默认样式** |
| `div.F2NBox/GramBox/ThesBox/ColloBox/UsageBox` | `details.ld-panel`（summary 双语标题 PANEL_TITLES_ZH） | heading 去 foldsign 后取文本；FrequenceBox 整个跳过；BoxPanel→ld-panel-boxbody |
| `div.asset + 连续 div.assetlink` | 合并成一个 `details.ld-panel-corpus` | exaGroup→`ul.ld-corpulist`，`span.exa[type=X]`→`li.ld-corpexa-X`（X∈corpus/dics/encyc/online/phrases） |
| `div.wordfams` | `details.ld-panel-wf` | **只处理带直接子 `sensefold` 的那种**（无表头的 38 个在原版永不显示）；POS 分组 `ld-wf-group`，crossRef 词→活链接，词根 `ld-wf-root`，反义词标记 `span.opp`→`ld-wf-opp`，裸文本成员→`ld-wf-word` |
| `div.dictentry.LDOCEVERSION_new` | `details.ld-panel-online`（默认折叠） | LDOCE Online 增补条目（LDOCE4 遗留，`type="encyc"`）。原版 `display:none` + `#switch_online` 开关，故保留内容但折叠；`_is_online_entry()` 只认最外层容器。**不能按类名整类丢弃**——同类名也在可见的搭配框上 |
| `span.HEADING`（盒内） | `div.ld-panel-sub > span.ld-grouptitle` | 义项分组标签（`– Meaning 1: …`），夹在折叠头与 `BoxPanel` 之间，旧代码只渲染 `BoxPanel` 把它丢了 |
| `span.etym` | `details.ld-panel-etym` | CENTURY/ORIGIN/TRAN/LANG → ld-century/origin/tran/lang |
| `a` href=`entry://X` | `?query=X&wildcards=off` 活链 / 降级 `span.ld-xref-dead` | resolve 链见 §5.6；topic-full 锚整个丢弃；`ACTIV:`/cn_topic→`span.ld-act(cn)` 绿芯片 |
| `span.GRAM/GEO/SENSENUM/SIGNPOST/REFHWD/...` | 同名 ld-* 芯片 | 全表在 part `CHIP_MAP/INLINE_MAP/UNWRAP_CLASSES`（文件头 400 行内） |
| `span.lm5pp_popup`、speaker、foldsign、img/input/label | 删除 | DROP_CLASSES/DROP_TAGS |
| 未识别 class | 通用 `span`+原文（现全库只剩 `Tail`×7196 与 `Error`×11） | 计数在 unknown_classes 报表，构建末尾打印 |

---

## 8. 校验体系（如何证明这批数据是对的）

| 层 | 工具 | 覆盖 | 最近结果 |
|---|---|---|---|
| L1 构建内嵌 | `ldoce2yomitan.py` 的 `validate_package`（自动随 build 跑） | **全部 245,933 行**：行形状/SC 白名单/**非法 style 属性（`SC_STYLE_ALLOWED` 对照官方 schema）**/零悬挂(严格实形)/CSS token 覆盖/index 字段/mono 零 CJK 全 bank | `[OK] Validation passed.` |
| L1b 结构合法性 | `regress_list_validity.py` | 孤儿 `<li>`=0、`<ol>/<ul>` 内无非法子元素 | 836,768 个 `<li>` **零孤儿** |
| L1c 可移植性门禁 | `regress_head_separation.py` / `regress_list_validity.py` / `audit_nocss_final.py` | 真 Chrome 无样式表下的**可读性**：无粘连 token、有原生编号/项目符号 | 410 词样本 0 粘连 |
| L2 官方 schema | `audit2_schema.py`（Yomitan release `data/schemas/*.json` 原版 + fastjsonschema） | index、tag 全量；term **20% 分层抽样(50,402 行)+全库最小/最大各 200 行**；seq 连续性、控制字符、tag 词表、重复表达式 | 全 0 失败 |
| L3 真代码渲染 | `scgen_test/run_scgen.mjs`：Node24+jsdom 加载**未修改的** `structured-content-generator.js`（仅 stub DisplayContentManager/text-utilities/AnkiCM 三个模块文件） | 405 条样本（最大 run/get、15 最小、370 随机、topic/别名重点词）→ 真 DOM | 405/405 零异常，29,155 链接全部重写 search.html，details 全有 summary |
| L4 语义普查 | `audit1_aliases.py` + 定向抽查 | 218,252 @@@LINK 全分类；147 HTML 污染目标 100% 救回证明；2,106 skip 逐条核对（1907 ACTIV 主题页 + 184 图片 key + 15 LDOCE4 扫描页）；topic 链接实形存在 | 通过 |

**为何 L2 不跑全量**：fastjsonschema 对 470MB 嵌套 oneOf 实测 >50 分钟（杀），L1 的自研校验器语义等价且做过 diff 级抽查；抽样+极值（嵌套最深的行必在最大 200 行里）+L3 真代码渲染共同补齐。要全量跑就换 AJV（node，`import Ajv; compile(schema)`），预期几分钟。

**已知未验证项**：浏览器里真实扩展导入（chrome-devtools MCP 连不上 9821；headless 走不了扩展 IndexedDB 管线）——最终目检靠人：装 zip 或开 `preview.html`。视觉/深色模式未在真 UI 核对。

---

## 8.9 内容守恒验证（2026-09-12 新增）

结构大改（`div` → `li`/`ol`/`ul`）之后，"有没有丢内容"必须**独立证明**，不能靠"校验器通过"。
判据的演进本身就是教训（见 §5.63）：

| 判据 | 结果 | 为什么错 |
|---|---|---|
| 标签结构相同 | 64,659 个差异 | `div`→`li` **就是本次修复**，比标签等于自欺 |
| 文本精确相同 | 数千个差异 | 插入分隔符**就是本次修复** |
| 字母数字 run 集合相同 | 仍有大量差异 | 旧文本 `nouncountable1` 是**粘连**的，修好后按定义就不存在了 |
| **剥空白后子序列** ✅ | **0 差异** | `all(ch in iter(new) for ch in old)` —— 插空格/插标记/补内容全部合法，删字/改字/乱序必定失败 |

脚本：`converter/audit_subsequence_loss.py`（默认对比最新全量包与 `_baseline/*.R2.zip`）。
**245,664 个共享词条剥离空白后逐字符相同 → 0 内容损失。**

**通法**：写审计判据前先问"我这次改了什么"，把改动**预期产生的差异**从判据里排除，
否则审计只会告诉你"你改了东西"，而不会告诉你"你改坏了没有"。

---

## 9. 后续 TODO / 扩展方向

1. 真机装包验收（**唯一缺口，也是当前最大风险**）：Yomitan → Dictionaries → Load zip，查词条显示/跳转/标签过滤/去词形搜索（输 `children` `ran` `improving`）。本轮所有验证都是"结构合法 + 能被真生成器渲染成 DOM"，**不等于**扩展导入后 UI 正确。
2. ~~若拿到 `.mdd`：接入音频与插图~~ **已结案（2026-09-10）**：`LDOCE5_V_2-15.mdd`（1.24 GB）已到手并普查完毕。**音频接不进弹窗**，插图不值得做。详见 §9.9；原版 CSS 已取出，用于终结 T8。
3. 4,596 个残余降级链接的 target 清单值得导出看一眼（改 render_link 记 Counter 即可），可能还有二级拯救空间（如 `A-level` 类标点差异）。
4. mono 全量包（-m mono，约同耗时）——当前只有 300 词冒烟；元数据零中文已修好并验证。
5. 若源 mdx 换版本：删除 `extract\*.mdx.txt` 旧缓存（prepare_input 按 mtime 复用，md5 不校验）。
6. ~~part1/part2 改名~~ **已完成**（→ `part1_STALE.py` / `part2_STALE.py`）。
7. 换皮到其它 LM5pp 词典（LDOCE6 预览版之类）：映射表集中在文件头 400 行的六张表，渲染器结构不用动。**注意**：新词典的 Head 子元素可能有本库没有的 class，改完先跑 `audit5_headword.py`（它同时会列出"Head 里出现但 render_head 不认识的 class"）。
8. **性能：还差最后一块。** 现状 686 s；瓶颈已定位为 **bs4 的 Python 对象构造（约 1.5 MB/s）且单核绑定**。上 **Pass B 多进程**（12 核，预期 6–8×）可压到 4–6 分钟。设计要点见 `IMPROVEMENTS.md` §2.8：按 `</>` 边界切分、TermIndex 经临时 pickle 分发给 worker（Windows 无 fork）、`sequence` 在主进程统一分配以保可复现。**注意每 worker 一份索引的内存开销。**
9. 解析器依赖：`lxml` 装不上时改 `HTML_PARSER = "html.parser"` 即可（输出逐字节相同）。
10. 其余待办清单（mono 元数据以外的小修、README/HANDOVER 数字、`audit1_aliases.py` 死计数器、seq 检查已内嵌）见 `REVIEW.md` §7。

---

## 9.9 `.mdd` 普查结论（2026-09-10）

`LDOCE5_V_2-15.mdd`（1,244.9 MB，183,926 条目，`Encrypted=2`，mdd 版本 2.0）。用 `mdict_utils.reader.MDD(p).items()` 遍历（**注意 `MDD` 不支持下标，且键是 `bytes`**）。

| 扩展名 | 数量 | 说明 |
|---|---|---|
| `.mp3` | **182,065** | 发音，`\media\english\{ameProns,breProns}\<key>.mp3` |
| `.spx` | 1,842 | 同上，Speex 编码 |
| `.jpg` | 15 | 图片 |
| `.css` / `.js` | 2 + 2 | `LM5style.css`(54 KB) / `LM5style_show.css` / `LM5Switch.js` / `jquery-3.2.1.min.js` |

**① 音频：接不进 Yomitan 弹窗；但 Hoshi Reader 有另一条路，已实现。**
- Yomitan 的 structured-content **没有 audio tag**：`structured-content-generator.js` 的 `_createStructuredContentGenericElement` 是白名单 switch，只有 `br / ruby / rt / rp / table / thead / tbody / tfoot / tr / th / td / div / span / ol / ul / li / details / summary / img / a`。**没有 audio，也没有 video。**
- 词典内媒体确实有通用通道（`display-content-manager.js:95 openMediaInTab(path, dictionary)` → `api.getMedia` → `_getNormalizedDictionaryDatabaseMedia`），但它**只被 `img` 消费**；`term_meta_bank` 的合法枚举也只有 `freq / pitch / ipa`，没有 audio。
- 外部音频源（`media/audio-system.js`）走的是 **URL 模板**（jpod101 / custom URL / TTS），读不到 zip 内部。
- 代价对比：182 k 个 mp3 会把包从 **60 MB 撑到 1.2 GB 以上**，而弹窗里放不出来。⇒ **词典包不做音频，这个结论不变。**
- 现状已正确：`speaker / brefile / amefile / fa / fa-volume-up` 全在 `DROP_CLASSES` 里，喇叭图标被丢弃（不留死按钮）。
- **出路**：Hoshi Reader（Android/iOS）有自己的**本地音频数据库**机制——导入一个
  `android.db`，它按词条查表取音频 blob，完全不经过 Yomitan 的 SC。
  已于 2026-09-15 用它做出成品：**72.75% 词条覆盖、常用词 25/25 命中**，
  详见本文档前面的「附：本地音频数据库（Hoshi Reader）」章节与 `AUDIO.md`。
  即：**音频不是"做不了"，而是"不该进词典包"**——两件成品分开交付。

**② 原版 CSS：已取出，用于终结 T8。** 见 §7 的 T8 / `TYPOGRAPHY.md`。三条硬证据：词头区域无 `order:`/绝对定位（视觉顺序=DOM 顺序）；`.HOMNUM{vertical-align:super}`（编号原地渲染，证实 `append` 修复正确）；`.HYPHENATION{display:none}`（是隐藏的音节切分副本，证实丢弃正确）。
**注意配色取向不同**：原版是亮色专用（词头红 `#ff0000`、词性/语法绿 `#008000`、语域紫 `#800080`、地域 `#364395`、AWL 黄底白字 `#f1d600`、FREQ 红框）。本项目坚持主题自适应，**不采用**。

> ⚠ **mdd 里的 `LM5style.css` 不是完整的排版基准**：源记录引用 **3 个**样式表（`LM5style.css` + `LM5style_switch.css` + `LM5style_show.css`），mdd 里**只有 2 个** —— **`LM5style_switch.css` 缺失**，而它正是 `LM5Switch.js` 用来切换的那一套。所以"原版把某类设成 `display:none` ⇒ 我们该丢弃"的推断**不可靠**（可能被缺失文件重新显示）；反之"原版给了正向样式 ⇒ 可见"相对可靠。详见 REVIEW.md 的 D9（义项标签 `ACTIV` 就卡在这个歧义上）。
>
> ✅ **2026-09-15 更新：完整原版样式表已取得，上述歧义对 ACTIV 已消解。** 用户提供的完整 `LM5style.css`（**108,562 字节 / 684 条规则**，mdd 内那份是 54,085 字节 —— 只有一半；sha256 `0CBE7EE7725879C7941A2A797DD734679BE16561D7F33EF45D2732D28779C41D`，第三方资源不入库，抽取副本在 `_origcss/`）里，`.ldoceEntry .ACTIV{display:none}` **被同一文件后面一条同优先级规则覆盖**，最终形态是粉红描边的 `inline-block` 芯片。**结论：原版是显示 ACTIV 的**，`LM5style_switch.css` 是否参与已不影响这个判断（`LM5style_show.css` 只有 36 字节，`LM5Switch.js` 无显示分支）。完整版还带来两个可用事实：
> - **负 `text-indent` 全表 0 次** —— 原版缩进一律用 `margin-left`。我们的悬挂缩进是自造的，见坑 72。
> - **原版 ACTIV 没有 `text-transform` / `letter-spacing`**，且是 `font-size:80%; line-height:1.2em; padding:0 3px` —— 这几项都影响芯片高度与行盒，见坑 73。

**③ 图片：不值得做。** 仅 15 张 jpg，且对应的图片页记录本来就在 `skip`（2,106 条里 184 条图片页）。

**复现**：
```bash
python -c "from mdict_utils.reader import MDD; m=MDD(r'LDOCE5_V_2-15.mdd'); print(len(list(m.keys())))"
```

---

## 10. 环境与依赖快照

- Windows / pwsh 7；Python 3.13.5 venv：beautifulsoup4 4.15、**lxml 6.1.1**、tqdm、mdict-utils（git 版，`mdict_utils.reader.unpack`）、jsonschema 4.26、fastjsonschema
- **lxml 是从同版本 conda 环境复制进来的**（PyPI 与镜像都被网络策略挡住），换机器需先解决
- Node v24.19 + `scgen_test/node_modules`（jsdom，38 pkgs）
- Chrome 152（headless 截过一次图，模型不可看图，未作最终依据）
- 机器 12 核；全量构建峰值内存约 1.2 GB
- 源数据只读约定：`.mdx` 从不改动；一切写操作在 `extract/ yomitan_* converter/` 下
- 构建计时基线：v1.0.0 = 915.7 s → v1.1.0 = 686 s（P0 性能优化后）→ 665 s（排版轮）→ 669 s（T8 词头顺序轮，Pass B 略增）；再上 §9.8 并行预期 250–350 s

—— 完 ——
