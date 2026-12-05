# Operations Memo: Patient Flow at Riverside Walk-In Clinic

*Synthetic sample document created for demonstrating and evaluating the copilot. Riverside
Walk-In Clinic is fictional, and every figure below is invented.*

## Little's Law

Little's Law links three measures of any stable process:

**L = λ × W**

- **L**: the average number of units in the system (here, patients in the clinic)
- **λ (lambda)**: the average arrival rate (patients per hour)
- **W**: the average time a unit spends in the system (hours per patient)

## Applying it to Riverside

On weekday afternoons, an average of **12 patients arrive per hour**, and each patient
spends an average of **30 minutes (0.5 hours)** in the clinic from check-in to checkout.

By Little's Law, the average number of patients in the clinic is 12 × 0.5 = **6
patients**.

## Recommendation

The waiting room has 8 seats. With 6 patients on average, the room is usually large enough,
but arrivals vary: on busy afternoons it fills up. The memo recommends a text-message
check-in system, so patients can wait elsewhere and the time spent inside the clinic (W)
falls.

## Bottleneck

Triage is the bottleneck: one nurse can assess about 14 patients per hour, close to the
arrival rate of 12, which leaves little spare capacity (utilization of about 86%).
