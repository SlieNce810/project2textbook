# 一批闭包怎样跨过线程边界？

给你两个任务。第一个把已有的字符串 `"alpha"` 交给接收方，第二个在执行时计算 `42.to_string()`。要求它们在同一个新线程上顺序执行。若首个任务 panic，调用者要能发现，第二个任务也不能再启动。

**先猜一次**　如果把 `Job` 里的 `FnOnce` 换成 `Fn`，编译器会在哪一行拦住你？再猜一次，单独删掉显式的 `'static` 会怎样？

本书面向读过 Rust 所有权、会运行 Cargo 测试的读者。目标是从空函数重建一次性批处理器，能解释不同错误为何发生在不同位置。范围限定在 [rust-jobs 样例](../../)，不涉及线程池调度。源码和测试基线为 [f4b2dff](https://github.com/SlieNce810/project2textbook/commit/f4b2dff8325aa2b669f4eb80553ae222b7a005a9)，基线之外没有源码修改。[实测环境](../engineering/EXPERIMENTS.md)为 Windows、Rust 1.100.1。

## 五分钟起步

从仓库根目录执行，先确认原始契约能通过。

```sh
cd examples/rust-jobs
cargo test --offline --locked --test contract
```

预期看到 3 项通过。想先自己写代码，直接跳到[重写练习](09-复现与迁移.md)。想先读懂原理，沿下表从上到下读，每一行都能回到代码核对。

| 阅读顺序 | 先做的预测 | 源码或记录 |
| --- | --- | --- |
| [00 知识地图](00-知识地图.md) | 哪些约束在调用前就生效？ | [构建清单](../../Cargo.toml) |
| [01–04 从约束到执行](01-从约束到执行.md) | panic 之后，谁能观察到任务被跳过？ | [成功与失败测试](../../tests/contract.rs#L10-L43) |
| [05–08 任务的类型](05-任务的类型.md) | 同一个别名，为什么有三种修改结果？ | [Job 和 run_batch](../../src/lib.rs#L3-L13)、[调试记录](../engineering/DEBUGGING.md) |
| [09–10 复现与迁移](09-复现与迁移.md) | 允许并行后，哪条验收条件先失效？ | [完整验收测试](../../tests/contract.rs)、[实验记录](../engineering/EXPERIMENTS.md) |
