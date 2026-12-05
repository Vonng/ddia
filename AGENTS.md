# 项目代理说明

项目背景与阅读入口见 [README.md](README.md)，开发、转换与验收命令见 [Makefile](Makefile)。

## OINK build baseline

As of 2026-12-05, this site uses OINK v1.9.0 with Hugo 0.171.0.
Keep CI and local builds on this baseline. Do not enable `--panicOnWarning`
or `HUGO_PANICONWARNING`; keep warnings visible and review them. The upstream
LibSass deprecation warning is accepted. No external Sass compiler is required.

## Editions and publishing inputs

Hugo builds native versions `v2` (default) and `v1` in Simplified Chinese
(`zh`, default), Traditional Chinese (`tw`, locale `zh-TW`), and English.
The six explicit content mounts in `hugo.yaml` are the publication boundary.
Each edition lives in `content/v1/{zh,tw,en}` or `content/v2/{zh,tw,en}`.
A chapter's source filename identifies its topic across editions. Its `slug`
retains the printed chapter number in the public URL. Hugo uses the topic for
the version switcher, Duo View, and canonical links. Keep the topic inventory
in `bin/book_sources.py` in publication order for the offline tools.

The public English chapter files contain an abstract, an opening, a closing
summary and numbered references. The first-edition selections originate in
the repository's `default-v1:en-us/` archive. Its chapter 5 opens with text
from the Part II introduction. Use the opening sentence in the
[publisher's chapter 5 preview](https://www.oreilly.com/library/view/designing-data-intensive-applications/9781491903063/ch05.html).
The second-edition manuscript
under `reference/v2/en/` and the publisher captures under `tmp/upstream/`
are translation inputs outside the published mounts. The home chapter lists
and per-part directories derive from the published Book metadata.

The old `/v1_tw/` subtree resolves to `/v1/tw/`. Preserve its chapter,
fragment, print and machine-readable addresses. Use `make check PUBLIC=/absolute/tmp/dir`
to validate the published module in a separate destination. When running the
OINK version-link checker on that output, pass `--version v1`. Its automatic
discovery also recognizes `v1_tw` by name; DDIA's checker covers these legacy
redirects and the default edition.

## Git 内容与大文件规则

用户于 2026-10-10 明确的通用仓库规则：

- 仓库默认保存源代码、配置和必要的轻量文档、元数据。构建产物、可执行文件、软件包、容器/虚拟机镜像、下载压缩包、数据库导出和大体积原始数据默认不进入 Git；文本格式的数据大文件同样需要检查。
- 在工作树内下载或生成上述文件之前，先选择仓库外的制品/数据位置，或补上合理的 `.gitignore` 规则并验证实际路径已被忽略，防止暂存和代理恢复/差异快照将它们写入 Git 对象库。
- 暂存、提交前检查新增文件的大小、类型和 staged 文件列表，只加入本次需要的源文件；不得用强制添加绕过忽略规则。优先保留来源清单、校验值及可复现的下载/构建方法。
- 对二进制素材、数据集或生成文件是否应纳入版本控制拿不准时，先问用户，再暂存或提交；确需例外时也先取得用户明确指示。
- 本规则不授权删除已有文件、stash、恢复快照或改写 Git 历史。忽略规则不会清除已存在的 Git 对象，历史清理需要单独明确范围。
