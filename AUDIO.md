# 英语发音库（Hoshi Reader/Fushi）

当前库由 **5 in 1 English Pronunciation Dictionary** 的五个音源和 **Oxford Dictionary of English 2024** 的一个音源组成。2026-11-18 的本地成品沿用文件名 `yomitan_audio/tld.db`。

| 音源 | 词条索引行 | 录音文件 |
|---|---:|---:|
| 韦氏 `webster` | 223,337 | 222,389 |
| 朗文发音词典 3 版 `lpd3` | 135,575 | 134,551 |
| 剑桥发音词典 18 版 `cepd18` | 120,948 | 119,320 |
| Vocabulary.com `vocab` | 84,796 | 82,973 |
| 柯林斯 `collins` | 71,416 | 66,489 |
| 牛津 ODE 2024 `ode2024` | 183,367 | 183,367 |
| **合计** | **819,439** | **809,089** |

成品约 3.05 GiB，按大小写合并后有 221,641 个词头。表中是这份本地成品的实测值。不同源文件或编码器版本构建的结果可能不同。

## 安装

- **Hoshi Reader** 在 `Settings` → `Advanced` → `Audio` 中启用 `Local Audio`，选择 `Import` 导入 `tld.db`。
- **Fushi** 在音频源对话框中选择「导入本地音频库」，然后选择 `tld.db`。

导入后可以查 `improve`、`abandon` 或 `ocelot` 试听。

公开 Release 提供朗文词典 ZIP。音频数据库和源文件由本地提供。

## 从源文件构建

准备 Python 3.11+ 和支持 `libopus` 的 FFmpeg。以下构建器使用 `mdict-utils 1.3.14` 验证过，可用 `python -m pip install mdict-utils==1.3.14` 安装依赖。

准备两个源文件目录：

- 5 in 1 目录含 `Sound.mdx` 和 `Sound.mdd`。
- ODE 2024 目录含 `Oxford Dictionary of English 2024.mdx` 和 `Oxford Dictionary of English 2024.1.mdd`。后者使用已经编码成 Opus 的音频。

在仓库根目录运行，替换示例源文件路径：

```text
python converter/build_five1_audio2.py --source "path/to/5in1" --db yomitan_audio/staging.db --apply
python converter/build_ode_audio.py --ode "path/to/ODE2024" --out yomitan_audio/staging.db
python converter/rebuild_compact.py --db yomitan_audio/staging.db --output yomitan_audio/tld.db
python converter/validate_audio_db.py --db yomitan_audio/tld.db --words improve,abandon,ocelot
```

5 in 1 脚本直接从 MDX 读取音频引用，缺失的 MDD 文件会计数报告。它逐批保存已完成的录音，因此失败后可以用原命令继续。若 FFmpeg 不在 PATH 中，传入 `--ffmpeg` 指定可执行文件。加上 `--dry-run` 可以先检查 MDX 引用。

压缩构建检查六个音源、词条录音对应关系和 SQLite 完整性。若成品路径已存在，用新的输出文件名，例如 `yomitan_audio/tld-next.db`。对已关闭的构建数据库，`rebuild_compact.py --db <文件> --apply` 会先保存一份完整备份，再原子替换原路径。运行前请为成品和备份预留空间。

## 格式与验证

- `entries` 存词头、音源、口音和文件名。 `android` 存对应音频，使用 `(source, file)` 匹配。
- 5 in 1 的 Speex 录音转成 Ogg Opus。口音来自原音频路径，柯林斯的口音字段留空。
- 精简库为 `entries(expression)` 和 `android(file)` 建索引。
- 本地库已通过 SQLite 完整性和逐词查询检查。完整 Hoshi 客户端的导入和播放还需要设备上的验证。
