# The game test

This is how the numbers in the README were made. The code that graded them is the code in this repo. The data is not here, so you can't rerun this part as is.

## What was tested

- **Lists of changes:** two balance patches for Deadlock, a game by Valve. The first came out on October 30, 2026. The second is a set of three patches on November 26, 27 and 29, 2026, counted as one.
- **Subjects:** all 44 playable characters.
- **Outcome:** how much each character's win rate moved after the patch.
- **Score:** helpful changes minus harmful ones for each character, held between -5 and 5. Changes made to every character were left out.
- **A right call:** the character landed on the predicted side of the middle character.

## Results

| | October | November |
|---|---|---|
| Expected to lose, right | 7 of 9 | 10 of 12 |
| Expected to gain, right | 15 of 18 | 3 of 7 |
| Rank correlation with the real change | 0.54 | 0.41 |
| 95% range for that | 0.25 to 0.78 | 0.03 to 0.72 |

Looking at both patches together, each harmful change cost about 0.8 points of win rate (95% range 0.5 to 1.1). Helpful changes had no effect I could measure (-0.6 to +0.4).

Changes to shared items were smaller still. Seven items changed on November 26, and none of them was among the eight biggest risers or fallers.

## Why to be careful

- **It was not blind.** I had seen both sets of results before I settled on the rule.
- **Two patches is a small sample.**
- **Win rates are a tug of war.** When one character loses more, others win more, so the calls are not independent.
- **Strong characters get weakened on purpose,** and they often drift back down anyway. Some of the right calls may be that.
- **Skill levels are mixed together.**
- **Some of the input was read by an AI model from web pages.** I spot checked it and did not check every row. A few changes were labeled the wrong way on the source page, and I left them as published.
- **Four of the characters were less than three weeks old** at the October patch, so players were still learning them.

## What was left out, and why

- **Win rate tables.** They were published by fan sites that don't say whether their data can be reused.
- **Patch notes.** They belong to Valve, and I found nothing that allows reposting them. The originals are on the [official changelog](https://forums.playdeadlock.com/forums/changelog.10/).

To repeat the test, collect the changes and outcomes yourself, put them in a folder called `private_data` (git ignores it) and run the tool on them.

This project is not affiliated with or endorsed by Valve. Deadlock is Valve's trademark.
