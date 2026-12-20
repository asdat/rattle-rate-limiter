// Offline example. Keys, costs and timestamps come from a trusted fixture.
include!("build/limiter.rs");
use std::{
    collections::BTreeMap,
    io::{self, BufRead},
};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let capacity: u64 = std::env::args()
        .nth(1)
        .ok_or("expected capacity")?
        .parse()?;
    let mut buckets = BTreeMap::<String, (u64, u64)>::new();
    for line in io::stdin().lock().lines() {
        let line = line?;
        let body = line.split('#').next().unwrap().trim();
        if body.is_empty() {
            continue;
        }
        let fields: Vec<_> = body.split_whitespace().collect();
        let [key, at, weight] = fields.as_slice() else {
            return Err("expected key tick cost".into());
        };
        let now: u64 = at.parse()?;
        let cost: u64 = weight.parse()?;
        let (tokens, last) = buckets.get(*key).copied().unwrap_or((capacity, 0));
        let (left, tick, status, delay) = step(capacity, tokens, last, now, cost);
        let decision = match status {
            0 => "INVALID".to_string(),
            1 => "ALLOW".to_string(),
            2 => match now.checked_add(delay) {
                Some(when) => format!("WAIT {delay} retry_at={when}"),
                None => format!("WAIT {delay} retry_at=out-of-range"),
            },
            _ => unreachable!(),
        };
        if status != 0 {
            buckets.insert(key.to_string(), (left, tick));
        }
        println!("{key} t={now} cost={cost} {decision} tokens={left} last={tick}");
    }
    Ok(())
}
