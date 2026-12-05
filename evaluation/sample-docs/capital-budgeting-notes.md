# Corporate Finance Notes: Capital Budgeting

*Synthetic sample document created for demonstrating and evaluating the copilot. NovaFab
is a fictional company, and every figure below is invented.*

## Three decision rules

- **Net present value (NPV):** the present value of a project's future cash flows,
  discounted at the cost of capital, minus the initial investment. Accept projects with a
  positive NPV. NPV accounts for the time value of money.
- **Internal rate of return (IRR):** the discount rate at which NPV equals zero. Accept a
  project when its IRR exceeds the cost of capital. IRR can mislead when comparing projects
  of different sizes, or when cash flows change sign more than once.
- **Payback period:** the time it takes for cumulative cash flows to repay the initial
  investment. Payback is simple, but it ignores the time value of money and any cash flows
  after the payback date.

## Worked example: the NovaFab machine

NovaFab is considering a new machine.

- Initial investment: **$500,000**
- Cash flow: **$150,000 per year for 5 years**
- Cost of capital: **10%**

The five-year annuity factor at 10% is 3.7908, so the present value of the cash flows is
$150,000 x 3.7908 = $568,618. The NPV is $568,618 - $500,000 = **$68,618**. Because the NPV
is positive, the machine creates value and NovaFab should accept the project.

The simple payback period is $500,000 / $150,000 = **3.33 years**.

## Common mistakes

- Discounting at the wrong rate (for example, the interest rate on one loan instead of the
  cost of capital).
- Ignoring the cost of working capital tied up by the project.
