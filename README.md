# Change impact reader

A quick way to analyze reported changes. Give it a list of what changed and it does four things:

1. **Reads** each change and works out whether it helps or hurts.
2. **Tags** who or what it affects, including the helpful changes that are easy to miss in a long list.
3. **Ranks** the likely impact on each subject.
4. **Grades** its own calls once the real outcomes are in.

The fourth step is the point. A fast read is only useful if you know how often it is right.

I tested it on video game patches. They make good test data because each patch is a dated list of changes, and thousands of matches show what happened next. The goal is to read other reported changes the same way, such as news. **It has only been tested on game patches, not on news.**

## What the test showed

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

The demo reads two patches for an invented game. All the sample data is made up, and it was built so that harmful changes matter more than helpful ones. It shows how the tool works. It does not show that the tool is right.

To run one list on its own:

```
python -m change_reader sample_data/spring_changes.txt --domain sample_data/domain.json --outcomes sample_data/spring_outcomes.csv
```

## Use it on something else

Nothing in the code is about games. Everything specific sits in one domain file:

| Setting | What it holds |
|---|---|
| `subjects` | Who or what can be affected, and the groups each one belongs to |
| `shared` | Things many subjects use, with the percent of cases that use them |
| `lower_is_better` | Words that mean a smaller number is good, like price or wait |
| `group_rules` | Words that tie a shared change to a group |
| `easy_to_miss` | How widely used, and how long the list, before a change gets flagged |

Changes go in a text file, one per line, as `Target: what changed OLD -> NEW`. Outcomes are a CSV with `subject`, `before` and `after`. The tests include a small list of shop changes to check that the code works outside games.

## Limits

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
