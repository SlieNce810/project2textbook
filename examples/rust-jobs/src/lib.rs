use std::thread;

pub type Job = Box<dyn FnOnce() + Send + 'static>;

/// Run one batch on a fresh worker, stopping at the first panic.
pub fn run_batch(jobs: Vec<Job>) -> thread::Result<()> {
    thread::spawn(move || {
        for job in jobs {
            job();
        }
    })
    .join()
}
