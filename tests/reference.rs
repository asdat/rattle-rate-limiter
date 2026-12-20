// Exercise the compiled body against a wider arithmetic oracle.
include!("../build/limiter.rs");

fn reference(cap: u64, balance: u64, last: u64, now: u64, cost: u64) -> (u64, u64, u64, u64) {
    if !(balance <= cap && last <= now && (1..=cap).contains(&cost)) {
        return (balance, last, 0, 0);
    }
    let credit =
        (u128::from(balance) + u128::from(now) - u128::from(last)).min(u128::from(cap)) as u64;
    match credit.checked_sub(cost) {
        Some(left) => (left, now, 1, 0),
        None => (credit, now, 2, cost - credit),
    }
}

fn main() {
    let values: Vec<_> = (0..=10)
        .chain([u64::MAX / 2, u64::MAX - 1, u64::MAX])
        .collect();
    let mut count = 0;
    for &cap in &values {
        for &balance in &values {
            for &last in &values {
                for &now in &values {
                    for &cost in &values {
                        assert_eq!(
                            step(cap, balance, last, now, cost),
                            reference(cap, balance, last, now, cost),
                            "cap={cap} balance={balance} last={last} now={now} cost={cost}"
                        );
                        count += 1;
                    }
                }
            }
        }
    }
    println!("{count} compiled cases matched the u128 reference");
}
