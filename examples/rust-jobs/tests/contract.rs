use rust_jobs::{run_batch, Job};
use std::sync::mpsc;
use std::thread;

#[test]
fn handles_empty_input() {
    run_batch(Vec::new()).unwrap();
}

#[test]
fn moves_captures_and_preserves_order_on_one_worker() {
    let caller = thread::current().id();
    let (first, rx) = mpsc::channel();
    let second = first.clone();
    let name = String::from("alpha");
    let jobs: Vec<Job> = vec![
        Box::new(move || first.send((thread::current().id(), name)).unwrap()),
        Box::new(move || {
            second
                .send((thread::current().id(), 42.to_string()))
                .unwrap()
        }),
    ];

    run_batch(jobs).unwrap();
    let seen: Vec<_> = rx.try_iter().collect();
    assert_eq!(seen.len(), 2);
    assert_ne!(seen[0].0, caller);
    assert_eq!(seen[0].0, seen[1].0);
    assert_eq!(seen[0].1, "alpha");
    assert_eq!(seen[1].1, "42");
}

#[test]
fn reports_panic_and_skips_remaining_jobs() {
    let (tx, rx) = mpsc::channel();
    let result = run_batch(vec![
        Box::new(|| panic!("job failed")),
        Box::new(move || tx.send(()).unwrap()),
    ]);
    assert!(result.is_err());
    assert_eq!(rx.try_recv(), Err(mpsc::TryRecvError::Disconnected));
}
