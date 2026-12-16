use std::thread;

pub type Job = Box<dyn FnOnce() + Send + 'static>;

pub fn run_batch(_jobs: Vec<Job>) -> thread::Result<()> {
    todo!()
}
