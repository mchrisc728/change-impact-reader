# Change impact reader

Compares two sets of files and highlights what is different: what was added, what was removed and what changed, with the biggest moves first.

Give it two files or two folders, before and after:

```
python -m change_reader compare sample_data/before sample_data/after --html report.html
```

```
prices.csv: changed (rows matched by item)
  + Standing desk  price 310.00, stock 5, supplier Fenwright, on sale no
  - Coat rack  price 30.00, stock 8, supplier Tamsin
  ~ Floor lamp: stock  12 -> 30  (+150%)
  ~ Floor lamp: price  60.00 -> 48.00  (-20%)

returns.txt: changed
  ~ line 4  You can return any item within [-30-] {+14+} days.
```

`--html` writes the same thing as a page, with old values in red and new ones in green.

## How it compares

| File | How it is matched |
|---|---|
| Tables (`.csv`, `.tsv`) | Row by row, using the column that names each row. It finds that column for you, or you set it with `--key`. |
| `.json` | Value by value. Lists of named things are matched by `id`, `name` or `key`. |
| Anything else that is text | Line by line, with the changed words marked |
| Not text | Only whether it changed, and its size |

Things that look like changes but aren't are left out: rows or lines in a new order, `10` written as `10.0`, and a file that was only renamed. If it can't match a table by row, it says so and compares line by line.

**Testing.** Tables of known values from before and after two real game patches, 326 values each, were built and compared. It found every change and nothing extra: 151 of 151 and 113 of 113. That checks the comparison. It doesn't check whether the tables were right to begin with. The patch data isn't in this repo.

## The second step: who does it help or hurt?

A list of differences doesn't say what matters. So there is a second command that takes a list of changes, works out who each one helps or hurts, ranks the likely impact, and grades its own calls once the real outcomes are in.

`compare --changes changes.txt` writes the number changes in the format this step reads.

I tested it on video game patches. They make good test data because each patch is a dated list of changes, and thousands of matches show what happened next. **It has not been tested on news or anything else.**

### What the test showed

I ran it on two real balance patches for the game Deadlock, from October and November 2026, across 44 characters.

| Call | October | November | Together |
|---|---|---|---|
| Expected to lose | 7 of 9 right | 10 of 12 right | 17 of 21 |
| Expected to gain | 15 of 18 right | 3 of 7 right | not reliable |

- **It can call who a list of changes will hurt.** It can't reliably call who will gain.
- **You can't reproduce these numbers from this repo.** The win rates came from other people's websites, which don't say their tables can be reused, so I left them out. [The game test](docs/game-test.md) explains how it was done and its limits.
- **It was not a blind test.** I had seen the results of both patches when I settled on the scoring rule. The next step is to write down the calls for a new patch before anyone knows how it turned out.

## Try it

You need Python 3.10 or newer. There is nothing to install, and there are no accounts or keys.

```
python demo.py
python -m unittest
```

The demo compares two folders from an invented shop, then reads two patches for an invented game. All the sample data is made up. The game data was built so that harmful changes matter more than helpful ones, so it shows how the tool works, not that it is right.

To run the second step on one list:

```
python -m change_reader impact sample_data/spring_changes.txt --domain sample_data/domain.json --outcomes sample_data/spring_outcomes.csv
```

## Use it on something else

The comparison needs no setup. For the second step, everything specific sits in one domain file:

| Setting | What it holds |
|---|---|
| `subjects` | Who or what can be affected, and the groups each one belongs to |
| `shared` | Things many subjects use, with the percent of cases that use them |
| `lower_is_better` | Words that mean a smaller number is good, like price or wait |
| `group_rules` | Words that tie a shared change to a group |
| `easy_to_miss` | How widely used, and how long the list, before a change gets flagged |

Changes go in a text file, one per line, as `Target: what changed OLD -> NEW`. Outcomes are a CSV with `subject`, `before` and `after`. The tests include a small list of shop changes to check that the code works outside games.

## Limits

- **A file that was renamed and edited shows as one removed and one added.** Only an exact copy counts as renamed.
- **Word and Excel files count as not text.** Save them as `.txt` or `.csv` first.
- **Two articles on the same subject won't line up.** It finds edits to the same content, not differences in meaning.

For the second step:

- **It reads lists, not articles.** A news story would first have to be turned into change lines. That step is not built.
- **It counts changes and does not weigh them.** A big change and a small one score the same.
- **Shared changes are only tagged.** Their effect on each subject is not scored, because the test could not show one.
- **It calls direction, not size.**

## Next

1. Write down calls for the next patch before it plays out, then grade them.
2. Weigh changes by size once there is enough data to check it.
3. Try one kind of reported change outside games that has a clear, dated outcome.

## How it was built

I built this with Claude. I decided what it should do and picked game patches as the test, and Claude wrote the code, tests and write-up from what I asked for.
