# Airline catering barset allocation

How many spare bars, how much overtime and how many packers does an airline catering unit need to have a packed barset ready for every flight?

This project models a catering unit that packs bars for one airline. It has 28 flights a day, 8 packers rostered and a KPI of 3.5 bars per packer per shift. That gives a capacity of exactly 28 bars a day, so there is **zero slack**. Every sick day, slow pack or extra flight eats into a buffer of 4 spare bars, and nothing tops it back up except overtime.

The goal is to compare ways of running the unit on the same simulated days:

1. **Reactive:** how it runs today, with overtime only when a flight is about to go without a bar.
2. **Buffer rule:** use overtime whenever spares drop below 4.
3. **Optimised:** a rolling 14-day MILP that plans packing, overtime and call-ins ahead.

## Findings so far

**1. With no overtime, the buffer only drains.** At 2% sickness, the average day loses 0.56 bars, and the 4 spares run out after a median of 11 days.

![Random walk of the spare-bar buffer](figures/01_buffer_random_walk.png)

**2. Most days give nothing back.** Across 8,400 simulated days (100 runs × 12 weeks), the average day loses 0.4 bars, 36% of days lose at least one bar and only 27% gain one back.

![Distribution of daily bar balance](figures/02_daily_balance.png)

**3. 8 packers a day means 17 on the books.** Each packer works 4 days in 7 and takes 28 days of holiday a year, so 56 shifts a week need 17 people. `rota.py` recalculates this whenever flights, the KPI or holidays change.

**4. Today's reactive way is caught out by slow shifts.** Bars are packed the day before they fly, and overtime is booked at the start of the shift, before anyone knows how fast it will go. Over 100 runs of 12 weeks, reactive gets 99.33% of flights out on time (1.3 late a week) for 4 hours of overtime a week. With no overtime, 2.8 flights a week go late. With perfectly predictable shifts, reactive would have no late flights at all, so every late flight comes from planning on average speed with no spares behind it.

![Baseline: reactive vs no overtime](figures/03_baseline.png)

**5. Keeping 4 spares almost removes late flights.** Overtime that tops spares back up to 4 cuts late flights from 1.3 a week to 0.02 (99.99% on time) and days ending with no spares from 23% to 1%, for 9.5 hours of overtime a week instead of 4. Normal hours keep packing until the 40-bar holding area is full, so good days bank spares for free and overtime only fills the gap.

![Three policies on the same days](figures/04_buffer_rule.png)

## How the model works

- **Pipeline:** a cart returns on day 1, is packed, and flies 3 days later in peak months (June to September) or 4 days later otherwise. In the daily loop, bars packed today fly tomorrow at the earliest.
- **Timing:** tomorrow's flights are known when today's packing is planned (ad-hoc flights are booked well ahead and schedule changes come at least a day before). Overtime and call-ins are booked at the start of the shift, knowing who turned up but not how productive the shift will be.
- **Storage:** the holding area takes 40 ready bars (with about 10 more in a spillover area, not used by default). Normal hours keep packing until it's full; the 4-spare target only decides when to use overtime.
- **Holidays** are planned into the rota, so 8 packers are rostered every day. Only sickness takes packers off on the day.
- **Daily disruptions:** sickness, packer productivity, flights moved to the day before or after, ad-hoc and cancelled flights, and carts returned late.
- **Recovery levers:** up to 2 hours of overtime per packer on shift, or calling a packer in on a day off for an extra shift.
- **Spec rules:** bonded and duty-paid stock never mix, and bars never swap between airlines.
- **Common random numbers:** every run is seeded, so each policy faces exactly the same days.

## Assumptions

Every number lives in `src/barset_opt/config.py`. These are assumptions, not measured data:

| Setting | Value |
|---|---|
| Sickness | 2% of rostered packers per day |
| Holidays | 28 days per packer per year |
| Shifts | 4 days in 7 per packer |
| Overtime | up to 2 hours per packer on shift |
| Call-in | one 10-hour shift, at most 2 packers a day |
| Peak months | June to September |
| Productivity | ±5% day to day |
| Moved, cancelled, ad-hoc flights | 2% moved, 1% cancelled, 1 ad-hoc flight every 2 weeks |
| Late returns | 5% of carts arrive a day late |
| Holding area | 40 ready bars, plus about 10 spillover |

## Project layout

```
src/barset_opt/
  config.py        all assumptions
  rules.py         spec compatibility and swap costs
  random_walk.py   buffer random walk (finding 1)
  data_gen.py      flight schedule and daily disruptions
  rota.py          packers per day and headcount
  policies.py      daily overtime and call-in decisions
  simulate.py      the daily loop that carries spares day to day
notebooks/         scripts that draw the figures
tests/             pytest suite
figures/           saved charts
data/              generated CSVs (not committed)
```

## Running it

Requires Python 3.11 or later.

```
pip install -r requirements.txt
pytest -q
python notebooks/plot_random_walk.py
python notebooks/plot_daily_balance.py
python notebooks/plot_baseline.py
python notebooks/plot_buffer_rule.py
cd src && python -m barset_opt.rota
```

## Status

- [x] Session 1: random walk and spec rules
- [x] Session 2: synthetic data and rota sizing
- [x] Session 3: daily loop with the reactive policy
- [x] Week 2: the buffer rule
- [ ] Week 2: the 14-day MILP
- [ ] Week 3: policy comparison across 100 runs, and parameter sweeps
- [ ] Week 4: write-up and final figures
