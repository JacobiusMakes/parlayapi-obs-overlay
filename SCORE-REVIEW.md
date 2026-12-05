# Call the basket under review

Harbor leads Valley 61–60 with eight seconds left in the fourth quarter of a fictional women’s college basketball game. Valley scores. The official first signals two, then stops play to check the shooter’s feet. Rehearse which score to show while the review is open.

[Download the scorebug](https://github.com/JacobiusMakes/parlayapi-obs-overlay/releases/download/score-review-v1/score-review.html) or [open the operator guide](https://jacobiusmakes.github.io/parlayapi-notebooks/broadcast-rehearsal/#call-a-shot-under-review).

## Play the timed rehearsal in OBS

Download the transparent movie that fits your canvas.

| Canvas | File |
| --- | --- |
| 1920 × 1080 | [Landscape movie](https://github.com/JacobiusMakes/parlayapi-obs-overlay/releases/download/score-review-media-v1/score-review-landscape.mov) |
| 1080 × 1920 | [Portrait movie](https://github.com/JacobiusMakes/parlayapi-obs-overlay/releases/download/score-review-media-v1/score-review-portrait.mov) |

Add a **Media Source** above your footage, select **Local File**, and choose the movie. Enable **Restart playback when source becomes active** to start the drill when you switch scenes. Leave **Loop** off for a single run.

Both silent movies run for 15 seconds at 30 fps. Valley gets two points at 0:03. At 0:05 the review opens. Hold the displayed score at 61–62 until the ruling at 0:09 makes it 61–63. The final appears at 0:12. These times are elapsed playback time. The game clock on the graphic stays at 0:05 during the review.

## Advance the cues yourself

![Fictional fourth-quarter review with Harbor on 61 and Valley on 62 at 0:05](docs/score-review.png)

[Print the one-page producer cue sheet](docs/score-review-cues.pdf) for the operator calling the plays.

1. In OBS Studio add a **Browser** source, check **Local file**, and select the downloaded HTML. Enter **1920 × 1080** for landscape or **1080 × 1920** for portrait. Use the same orientation as your canvas.
2. Right-click the source and choose **Interact**. Click the scorebug once per cue. Right Arrow, Enter and Space also advance. Left Arrow steps back and Home resets the rehearsal. Reloading the file starts the game at 0:08.
3. Have the backup operator read the game clock, both scores and the ruling aloud after each change. The last cue holds until you reset it.

| Producer cue | Clock | Harbor–Valley | What viewers see |
| --- | --- | --- | --- |
| Valley has the ball | 0:08 | 61–60 | Valley possession |
| Official signals two | 0:05 | 61–62 | Basket counted · 2 points |
| Review begins | 0:05 | 61–62 | Official review · 2 or 3? |
| Official signals three | 0:05 | 61–63 | Review complete · 3 points |
| Time expires | 0:00 | 61–63 | Final |

The correction adds one point to Valley’s displayed score. The game clock stays at 0:05 throughout the review. This file runs entirely on your computer. It has a transparent canvas, uses system fonts, and needs no account, data feed or network connection.
