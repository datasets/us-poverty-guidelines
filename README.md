Working full time for a year at the US federal minimum wage of $7.25 an hour pays $15,080. The 2026 federal poverty guideline for one person is $15,960. In every year with a guideline from 1965 to 2024, the job paid more than the guideline; since 2025 it has paid less.

## Federal poverty level 2026

| People in household | 48 states and DC | Alaska | Hawaii |
|---|---|---|---|
| 1 | $15,960 | $19,950 | $18,360 |
| 2 | $21,640 | $27,050 | $24,890 |
| 3 | $27,320 | $34,150 | $31,420 |
| 4 | $33,000 | $41,250 | $37,950 |
| 5 | $38,680 | $48,350 | $44,480 |
| 6 | $44,360 | $55,450 | $51,010 |
| 7 | $50,040 | $62,550 | $57,540 |
| 8 | $55,720 | $69,650 | $64,070 |
| Each extra person | $5,680 | $7,100 | $6,530 |

Income is before tax, in dollars a year. The next guidelines are expected between mid-January and early February 2027.

## What stands out

- **Double, then below.** In 1968, full-time minimum-wage pay was about twice the guideline for one person ($3,293 against $1,600). In 2024 it was only $20 above. In 2026 it is $880 below.
- **One wage once nearly supported four.** The $1.60 minimum of February 1968 came to $3,328 a year, just over that year's $3,300 guideline for a family of four; averaged over the year, pay came to just under it. Since 2024, even two full-time minimum-wage jobs ($30,160) have fallen short of it.
- **Congress stopped it falling in 2010.** Prices fell in 2009, which would have cut the guideline and people's eligibility for benefits. Congress kept the 2009 figures in force until the end of May. HHS then recalculated, and after rounding the figures came out the same, so the guideline stayed at $10,830 for one person.
- **Farm families had a lower line until 1982.** In the 48 states the last farm guideline for four people was $7,910, against $9,300 for everyone else.

## Data

- `data/poverty-guidelines.csv`: the guideline for households of one to eight people, plus the amount for each extra person, every year since 1965 except 1966. The farm series for the 48 states also has no 1972 figures in the HHS workbook. Alaska and Hawaii have their own from 1970.
- `data/minimum-wage-comparison.csv`: the guidelines for one and four people in the 48 states next to full-time pay (2,080 hours) at the federal minimum wage. When the minimum wage changed during a year, each rate counts for the days it was in force; the rates on 1 January and 31 December are there too.

## Caveats

- "Federal poverty level" usually means these guidelines, which set eligibility for programs such as SNAP and Head Start. The Census Bureau counts people in poverty with a separate set of thresholds; see [US poverty rate](https://datahub.io/core/us-poverty-rate).
- Dollars are those of each year, not adjusted for inflation.
- Many states set a [higher minimum wage](https://datahub.io/core/us-state-minimum-wage). Before 1978 some newly covered jobs had a lower federal minimum; we use the main rate.
- Years are as HHS labels them. The 1971 guidelines, issued in November 1971, are listed as published in January 1972 for most areas.
- We corrected three slips in the HHS workbook, all for Hawaii (1975, 1985 and 2016), from the Federal Register. The `note` column marks these and a few oddities we left alone.

## Source and licence

Guidelines: US Department of Health and Human Services, [ASPE](https://aspe.hhs.gov/topics/poverty-economic-mobility/poverty-guidelines). Minimum wage: US Department of Labor, [history of federal minimum wage rates](https://www.dol.gov/agencies/whd/minimum-wage/history/chart). Both are US federal government works, in the public domain in the US. Percentages and yearly pay are calculated by DataHub.

## Upkeep

Updated monthly, and weekly in January and February, when HHS issues the new guidelines.
