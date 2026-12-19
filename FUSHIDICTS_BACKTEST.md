# 接手文档：fushidicts 英语查词回测

> 写于 2026-12-12。对象：接手「用 LDOCE5++ 回测 fushidicts 英语查得率」这件事的人/AI。
> 结论先行：**变形还原没问题（99.5%），问题在「分词粒度」——重叠词条抢词。**

---

## 1. 目标

用一本真实的英语词典（LDOCE5++，245,933 条）回测 `C:\workspace\fushi` 里的
`fushidicts` 引擎，回答：

1. 单词：例句在考某个词头时，在**整句**里能不能查到这个词头？
2. **短语：多词词头的查得率是多少、丢在哪里？**（重点）
3. 引擎在英语上有哪些可改进的地方？

## 2. 环境与构建

引擎是 C++，通过 `fushidicts_ffi.dll` 暴露 C 接口，用 Python ctypes 调。

```bash
# 配置（VS 2022 自带的 cmake，不需要装独立 cmake）
CMAKE="/c/Program Files/Microsoft Visual Studio/2022/Community/Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe"
cd /c/workspace/fushi/native/fushidicts
"$CMAKE" -S . -B build-win -G "Visual Studio 17 2022" -A x64
"$CMAKE" --build build-win --config Release --target fushidicts_ffi -- -m
# 产物：build-win/Release/fushidicts_ffi.dll（约 1 分 45 秒）
```

依赖全部 vendored（glaze / zstd / libdeflate / utf8proc / unordered_dense），离线可编。
`build-win/` 是本项目新建的目录，不要提交进 fushi 仓库。

词典导入 + 装载（缺一步结果就全空）：

```python
h = dll.fushidicts_create()
dll.fushidicts_load_transforms(h, open("en.json").read().encode())          # 必须
dll.fushidicts_load_transforms(h, open("en_irregular.json").read().encode()) # 必须
dll.fushidicts_add_term_dict(h, r"...\_tmp\fd_ldoce5pp\LDOCE5++ (LM5pp)")    # 注意是内层目录
```

- 规则文件在 `C:\workspace\fushi\fushi\assets\transforms\`，按语言一份 JSON（含 `language` 字段），
  app 读 `manifest.json` 后逐份调用。**不加载的话所有变形还原都是关的。**
- `fushidicts_import(zip, out_dir, breadcrumb)` 吃 Yomitan 包，产物是 `out_dir/<词典名>/`，
  `add_term_dict` 要传**那个内层目录**，不然查不到任何东西（不报错，静默返回空）。

## 3. 关键 API 语义（踩过坑才写下来的）

| 接口 | 语义 | 坑 |
|---|---|---|
| `fushidicts_query(h, word)` | 精确 + 弱还原 | **不走完整去屈折**，用它测变形会得出错误结论 |
| `fushidicts_lookup(h, text, max, scan)` | **只匹配文本开头**的最长条目 | 传整句只返回第一个词的命中，不是全句扫描 |
| `fushidicts_tokenize(h, text, n, scan, readings)` | 左到右**贪心最长匹配**，返回每段长度 | 只返回长度，不返回命中词条，要自己对每段再 lookup |
| `fushidicts_match_length(h, text, scan)` | 文本开头的最长匹配长度 | 只能从 0 位置开始，不能指定 offset |
| `max_results` | 结果条数上限 | app 默认 16；只取 1 会错过排在后面的正确词条 |

`LookupOptions::materialize=false`（跳过释义解压）能显著提速，但 **FFI 没有导出这个开关**，
要用得改 `fushidicts_ffi.cpp`。当前回测没改源码，靠“只取 expression + 控制 maxResults”提速。

## 4. 测试口径的演进（三个错误，别重犯）

1. **用 `query` 而不是 `lookup`** → 变形全废，得出 96.93% 的假数字（正确 97.50%）
2. **每段只取 1 条结果**（`lookup(seg, 1)`）→ 把“短语排在第一条、单词排在后面”的情况误判成未命中，
   单词口径少了 6 个百分点
3. **把词条名下所有例句都算成“该词头的例句”** → 大量例句其实在考含它的短语
   （`aback` 名下挂着 “was taken aback”），把 96.01% 稀释成 87.72%

真值只用词典自带的 `ld-nodew` 标注（例句里被标出的那段），**不要自己生成词形** ——
用朴素规则生成的样本会天然落在引擎规则族里，等于自证。

## 5. 最终方法与数字

样本：从 LDOCE5++ 抽出 `(词头, 例句, 标注段)` 共 **298,429 对**（6 个 `term_bank` 全量）。

判定：`tokenize(句子)` → 每段 `lookup(段, max=16)` → **任意一条结果的 expression == 词头** 即算查到。

| 口径 | 对数 | 查得率 |
|---|---:|---:|
| 单词词头，标注段 == 词头本身 | 74,348 | **96.01%** |
| 单词词头，标注段 ⊃ 词头 | 51,433 | 75.74% |
| **短语词头，标注段 == 短语** | **21,717** | **89.78%** |
| 短语词头，标注段 ⊃ 短语 | 2,390 | 65.69% |
| 全部 (H,S)（含例句里根本没这词） | 148,541 | 76.56% |

辅助结论（另一批测试）：

- **变形还原闭环**（17,705 个样本，答案已知）：99.51% 还原正确，真错 0.011%
- 不规则（went→go、better→good）、短语动词（gave up→give up）、所有格（company's→company）都对
- 语料 token 级查得率 97.50%；若引擎做大小写折叠可到 98.25%（`english`/`English`、`nato`/`NATO`、`x-ray`/`X-ray`）
- 速度：单次 lookup 0.05–0.07 ms；分词路径 6 进程 220 对/秒/进程，298k 对 ≈ 4 分钟

## 6. 未命中归因（核心结论）

### 单词（2,968 条未命中）

| 原因 | 占比 | 例子 |
|---|---:|---|
| **被多词段吞并** | **96.0%** | `aback` ← “taken aback”；`about` ← “got about”；`accord` ← “signed a peace accord in” 被整段匹配成 `sign in` |
| 大小写 | 1.9% | 词典是 `Comfort`/`Crest`，句子是小写 |
| 其它 | 1.7% | `apoplectic`、`droppings` |
| 切出来却没查到 | 0.4% | `Incorporated` |

### 短语（2,219 条未命中）

| 原因 | 占比 | 例子 |
|---|---:|---|
| **短语首词被重叠条目吃掉** | **66%** | `active ingredient` → 段是 `the active`；`air conditioning` / `air force` → 段是 `The air` |
| **被更长的重叠条目整段吞并** | 31% | `academic year` → `the school/academic year`；`all but` → `in all/everything but name` |
| 首词被切成单字 | 3% | `Dow Jones Index` → 段是 `D` |

**关键证据：这些“抢词”的段都是词典里的真词条**

```
lookup("the active")          → ['the active']
lookup("the air")             → ['the air']
lookup("the academic year")   → ['the school/academic year']   ← 斜杠变体条目
lookup("in all but name")     → ['in all/everything but name']
lookup("active ingredient")   → ['active ingredient', 'active']   ← 单独查完全正常
```

所以短语查不到**不是“没有这条”**，而是**同一位置有多条合法条目时，贪心只给最长的一条**，
且只给得出一条 —— `active ingredient` 被 `the active` 挡死，永远不可能成立。

## 7. 改进建议

| 优先级 | 改动 | 预期 |
|---|---|---|
| **P0** | 分词/查询返回**所有重叠条目**，而不是只返回最长 | 短语 89.78% → 接近 100%，改动小 |
| **P0** | 提供“以指定 offset 为锚”的匹配（`match_length` 目前只认开头） | 阅读器点击 `ingredient` 时不受前文影响 |
| P1 | 短语匹配限制跨度（≤3–4 词），禁止短语动词无限跨词插入宾语 | 消掉 `signed a peace accord in → sign in` 这类**错误**长匹配 |
| P1 | 重叠优先级：冠词开头的名词条目（`the active`）让位于多词短语 | 减少误切 |
| P2 | 大小写折叠（含全大写缩写 `nato`→`NATO`） | +1.9%（单词口径） |
| P2 | 连字符：分词不在 `-` 处硬切（`above-mentioned`、`fine-tooth comb`） | 补 0.3% |
| — | **不要动变形规则**，它已经是对的 | — |

## 8. 文件清单

| 文件 | 作用 |
|---|---|
| `_tmp/fd.py` | ctypes 绑定（结构体 + `lookup_exprs` 轻量封装 + `open_dict`） |
| `_tmp/BACKTEST_PLAN.md` | 方案（口径、指标、效率设计） |
| `_tmp/bt_prep.py` | 抽 `(词头, 例句, 标注段)` → `_tmp/bt/pairs.tsv`（298,429 行） |
| `_tmp/bt_tok2.py` | **并行 worker**（分词 + 每段多条结果），`python bt_tok2.py <i> <N>` |
| `_tmp/bt_phrase.py` | 短语专项：A/B 分桶 + 归因 |
| `_tmp/bt_phrase_cause.py` | 短语未命中的段级归因（首词被吃 / 整段吞并 / 切碎） |
| `_tmp/bt_swallow.py` | 单词未命中的吞并归因 |
| `_tmp/bt/t3_*.tsv` | 逐对结果（layer / hit / quality / 词头 / 标注段 / 句子） |
| `_tmp/bt/t3count_*.json` | 各分片计数 |
| `_tmp/test_c.py` | 变形还原闭环测试（99.51%） |
| `_tmp/case_ceiling.py` | 大小写折叠的收益测算 |

复现全量（约 4 分钟）：

```bash
cd /c/workspace/ldoce
python _tmp/bt_prep.py                      # 生成 pairs.tsv
for i in 0 1 2 3 4 5; do
  python _tmp/bt_tok2.py $i 6 > _tmp/bt/t3w$i.log 2>&1 &
done
wait
python _tmp/bt_phrase.py                    # 短语专项
```

## 9. 已知未做 / 待验证

- **B 桶（标注段 ⊃ 短语）65.69% 没有细拆** —— 这部分是“短语嵌在更长条目里”，值得单独定性
- 只测了 LDOCE5++ 一本；`OALDPE10` 这类**整本没有词性**的词典是另一个已知坑
  （仓库 `tests/en_inflection_lookup_test.cpp` 记录过：空 rules 会让变形表整本失效，
  靠 `term_rules.flag` sidecar 兜底）
- 没测中日混合文本、没测 `chinese_simp_to_trad`、没测频率/音调富化
- 性能只测了 Python 侧；`materialize=false` 的收益需要改 FFI 才能测

## 10. 工程注意

- Windows 上没有 `cmake` 命令，用 VS 自带的那个路径（见 §2）
- Bash 里 `python - <<'PY'` 遇中文引号/单引号容易炸，复杂脚本**写成 .py 文件再跑**
- `pairs.tsv` 用 Tab 分隔，句子里的 Tab 已替换成空格；`t3_*.tsv` 里句子截断到 60 字符，需要全文回 `pairs.tsv` 找
- 并行 worker 每个进程独立 `create()` 一个 handle，内存约 58 MB，6 进程无压力
- 结果按句串缓存（`seg_cache`）能省一半时间（同一句常被多个词条引用）
