# 调试记录

## 单变量实验中，删除显式生命周期后为什么还能通过

**现象**　在 [`Job`](../../src/lib.rs#L3) 上仅移除 `+ 'static`，原先 3 个集成测试仍然通过。实验基于 `f4b2dff` 的独立副本。

**两个解释**　可能是类型放宽了，但现有测试只用拥有所有权的值，无法发现变化。也可能是省略后仍有相同的约束。

**区分方法**　在这个副本新增 `tests/borrow.rs`，直接在赋值处要求一个捕获短借用的闭包满足 `Job`，刻意不调用 `run_batch`。

```rust
use rust_jobs::Job;
#[test]
fn borrowed() {
    let text = String::from("hello");
    let view = &text;
    let job: Job = Box::new(move || println!("{view}"));
    job();
}
```

**实测**　在项目目录运行 `cargo test --offline --locked --test borrow`，编译器报告 `E0597`。诊断指向 `&text`，并注明 `Job` 需要 `'static`。即使还没把任务交给线程，类型别名已排除了这次借用。

**结论**　此处符合 [Rust 默认对象生命周期规则](https://doc.rust-lang.org/reference/lifetime-elision.html#default-trait-object-lifetimes)。实验揭示了默认值，无需修复原实现。该反例只放在实验副本，日常回归套件保持可编译。
