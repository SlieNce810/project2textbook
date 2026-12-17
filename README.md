# project2textbook

**把一个做完的项目，变成一门能自己重新实现的课。**

`$project-to-textbook` 是一个中文 Codex Skill。它从真实输入追到源码、提交和测试，把设计取舍、语言特性与调试过程组织成教材，再用可以失败的实验检验你有没有掌握。

[阅读 Rust 样书](examples/rust-jobs/docs/learning/README.md) · [直接做练习](examples/rust-jobs/docs/learning/09-复现与迁移.md) · [查看技能指令](.agents/skills/project-to-textbook/SKILL.md)

## 先试一道题

```rust
pub type Job = Box<dyn FnOnce() + Send + 'static>;
```

让两段不同的闭包在一个工作线程中顺序执行。单独删掉 `Send`、换成 `Fn`、删掉显式的 `'static`，三次修改会在哪里失败？有一次修改通过了全部原始测试。你会补什么反例？

[样书第 5–8 章](examples/rust-jobs/docs/learning/05-任务的类型.md)给出推导，[实验记录](examples/rust-jobs/docs/engineering/EXPERIMENTS.md)保留环境和实际观察。也可以先打开[空实现](examples/rust-jobs/practice/answer.rs)，用同一组测试独立重写。

## 安装

在 Codex 对话中发送以下请求。已安装时可直接跳到下一节。

```text
$skill-installer 从 https://github.com/SlieNce810/project2textbook/tree/main/.agents/skills/project-to-textbook 安装 project-to-textbook。
```

也可以克隆仓库并在仓库内使用，或把 [project-to-textbook 整个目录](.agents/skills/project-to-textbook)复制到目标项目的 `.agents/skills/`。保留 `references/`、`assets/`、`scripts/` 与 `agents/`。如技能列表未刷新，可重启 Codex。[Codex 技能发现与安装说明](https://developers.openai.com/codex/skills)

## 在自己的项目里使用

打开目标项目，在 Codex 对话中输入。选择符合当前阶段的一条即可。

### 已有项目，生成全书

```text
$project-to-textbook 把当前项目写成中文学习教材，保存到 docs/learning/。
从一个真实输入追到结果，结合 Git 历史和测试解释关键取舍。
我有编程基础，希望能独立重写核心模块。给出实验接口和验收测试，先不展示答案。
```

### 大型仓库，先学一条路径

```text
$project-to-textbook 只研究这个 UE 版本里一次 Actor Tick 从注册到执行的路径。
给我一张调用图、关键源码和断点、一个能改变执行条件的实验。
请区分源码能确认的行为与还需要在编辑器里验证的行为。
```

### 边开发边记录

```text
$project-to-textbook 为当前项目接入长期工程学习记录，保留已有 AGENTS.md 指令。
在 docs/engineering/ 初始化四类记录。以后记录关键决策、调试证据和实测结果。
```

### 审计多卷教材

```text
$project-to-textbook 只审计 docs/learning/，先不要改文件。
从各卷基线逐提交核查到 HEAD，再核对暂存、未暂存和未跟踪的改动。
重点找跨模块解耦带来的遗漏。逐卷列出证据、缺口和建议，最后检查全书链接与行号。
```

例如，平台实现已改成可替换接口，启动卷却仍写着直接调用。审计会沿依赖关系回查启动卷、平台卷和对应实验，并区分已提交的接口改动与只在本地生效的配置。只审查时保留教材原文。

### 更新、练习和验收

```text
$project-to-textbook 根据上次教材的 Git 基线和当前工作树，只更新受影响的章节、图和实验，保留我的手写笔记。
```

```text
$project-to-textbook 根据我提交的练习实现和验收结果，找一个能暴露缺陷的最小反例。先给一个提示，最后再出一道迁移题。
```

## 产物与范围

| 环节 | 交付内容 | 使用方式 |
| --- | --- | --- |
| [工程记录](.agents/skills/project-to-textbook/references/engineering.md) | `docs/engineering/` 下的 DECISIONS、DEBUGGING、TECHNIQUES、EXPERIMENTS 四份 Markdown | 保留实际考虑的选择、失败原因和验证结果 |
| [教材编排](.agents/skills/project-to-textbook/references/textbook.md) | `docs/learning/README.md`、知识地图和十章内容 | 从问题建模、架构、选型和调用链读到源码、语言特性、底层机制与复盘 |
| [复现实验](.agents/skills/project-to-textbook/references/labs.md) | 预测题、最小对照、独立实现、验收和综合考核 | 先写预测，再动手，最后改变需求检验迁移能力 |
| [同步审计与增量维护](.agents/skills/project-to-textbook/references/update.md) | 逐提交清单、分卷影响、版本状态和待验证项 | 追溯前置解耦，只更新受影响内容，改动后校验全书 |

教材区分 **源码确认、运行验证、已记录决策、推断、待验证**。没有 Git 历史时保留证据缺口。只做教学时默认保留业务源码。生成全书不会自动把长期规则写入项目，只有要求持续接入时才合并 [AGENTS.md 片段](.agents/skills/project-to-textbook/assets/engineering-instructions.md)。

## 本地工具与验证

核心教学由 Codex 完成。随附的 Python 3.9+ 脚本仅用标准库，负责初始化、列出变更和检查教材链接。在目标仓库根目录执行，将 `<skill>` 替换成技能目录。Windows 终端可用 `python -X utf8` 运行。

```sh
python "<skill>/scripts/workflow.py" init --root .
python "<skill>/scripts/workflow.py" init --root . --agents
python "<skill>/scripts/workflow.py" changes --root . --since HEAD~1 --history
python "<skill>/scripts/workflow.py" check --root .
```

- 初始化时前两条任选一条。`--agents` 额外写入长期规则，已有同类要求时先检查是否需要手动合并。
- `changes` 需要 Git。把 `HEAD~1` 换成教材实际基线。`--history` 额外列出每次提交的文件、基线到 HEAD 的净变化，以及浅克隆和历史分叉提示。即使一次改动随后被撤销，也能在提交清单中找到它。省略此选项可快速查看工作树概况。
- `check` 会检查全部卷的常规本地 Markdown 链接和源码行号范围。教材修改后运行至零报错，再回到源码核对符号和语义。脚本无法判断某个重构是否影响某一卷，这部分由 Codex 结合实际差异分析。

从本仓库根目录验证脚本、样书与 Rust 参考实现。仅 Rust 样例需要 Cargo 和链接器，无第三方 crate。

```sh
python -X utf8 -m unittest discover -s tests -v
python -X utf8 .agents/skills/project-to-textbook/scripts/workflow.py check --root examples/rust-jobs
cargo test --offline --locked --manifest-path examples/rust-jobs/Cargo.toml --test contract
```

以下命令单独验收你的练习版本。空实现预期三项失败，完成后目标为三项通过。

```sh
cargo test --offline --locked --manifest-path examples/rust-jobs/practice/Cargo.toml --test contract
```
