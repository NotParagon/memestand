# Uncle Butter

The world's most unnecessarily serious food critic. An openly AI-generated character for short-form social video: Las Vegas local restaurant reviews, plus deadpan bits about cheap food.

He will review a Costco hot dog with the same intensity as a $500 Michelin-starred meal.

- Proposed handle: **@UncleButter** (Instagram / TikTok)
- Every video is labeled AI-generated
- Original character — not a likeness of any real person
- He should be recognizable within the first second of every video

## Character

- **Age:** around 48
- **Hair:** exaggerated silver-blond pompadour
- **Face:** thick dark eyebrows, oversized amber-tinted aviator glasses, prominent nose, slightly round face, intensely serious expression
- **Outfit:** burgundy velvet blazer, cream turtleneck, gold pinky ring
- **Signature accessory:** a tiny golden tasting spoon
- **Personality:** extremely confident, sophisticated, eccentric, and unintentionally hilarious
- **Catchphrase:** “This changes everything.”

Reference portraits (front, three-quarter, side profile, and full body) live in [`refs/`](refs/).

## Master image prompt (Runway)

Use this prompt to generate or refresh the master character still. For later stills, keep the same wardrobe and face, and pass the images in `refs/` as character references.

```
Ultra-photorealistic portrait of an eccentric 48-year-old male celebrity food critic named Uncle Butter. Exaggerated swept-back silver-blond pompadour, thick dark eyebrows, prominent nose, oversized amber-tinted aviator glasses, slightly round face and an intensely serious expression. Wearing a burgundy velvet blazer, cream turtleneck and gold pinky ring. Holding a miniature golden tasting spoon. Distinctive, slightly ridiculous but believable human appearance. Natural skin texture, realistic facial proportions, cinematic lighting, vintage European culinary aesthetic, neutral beige studio background, waist-up portrait, looking directly into the camera, vertical 9:16 composition.
```

The same text is in [`prompts/master-image-prompt.txt`](prompts/master-image-prompt.txt).

## Episode 1: the $1.50 Costco hot dog

Uncle Butter sits in a crowded warehouse food court, takes a bite, freezes, removes his glasses, and treats a cheap hot dog like a life-altering discovery.

**Image-to-video prompt** ([`prompts/01-costco-hotdog-i2v-prompt.txt`](prompts/01-costco-hotdog-i2v-prompt.txt)):

```
Uncle Butter sits at a crowded warehouse food court holding a hot dog. He slowly takes a bite, freezes completely, removes his amber glasses and stares into the distance with overwhelming emotional intensity. He slowly looks directly into the camera as if he has discovered the meaning of life. Deadpan comedy, realistic human movement, candid smartphone footage, subtle handheld camera motion, natural lighting, vertical 9:16 video.
```

**Dialogue:**

> One dollar and fifty cents. I've wasted my entire life. This changes everything.

The first two lines are the episode hook. The catchphrase closes the reel. Timing, captions, and edit notes are in [`episodes/01-costco-hotdog/script.md`](episodes/01-costco-hotdog/script.md). The finished 14-second vertical cut is [`episodes/01-costco-hotdog/uncle-butter-costco-hotdog-review.mp4`](episodes/01-costco-hotdog/uncle-butter-costco-hotdog-review.mp4).

## Locked voice

- Provider / model: Runway `generate_speech`, `eleven_v4`
- Preset voice: **Vincent**
- Character: deep, theatrical, refined middle-aged male
- Sample: [`voice/uncle-butter-voice-vincent.mp3`](voice/uncle-butter-voice-vincent.mp3)

Reuse this exact preset on every episode. Details are in [`prompts/voice.md`](prompts/voice.md).

## Production workflow

1. **Create the master character.** Generate front-facing, side-profile, full-body, and three-quarter reference images and keep them in `refs/`.
2. **Runway scenes.** Reuse those same character references to generate new locations and animate short scenes.
3. **Script.** Write comedic scenes and dialogue for a 10–20 second clip.
4. **Voice and edit.** Generate speech with the locked Vincent voice, add captions, and cut the reel. Label it AI-generated on screen.
5. **Instagram and TikTok.** Publish consistently, and always label the character as AI-generated.

## Vegas local restaurants

Cheap-food bits (Costco, Taco Bell, and the rest of the backlog) sit alongside a Las Vegas foodie series. For local episodes, pull a restaurant's top Yelp dishes, have Uncle Butter talk them up, and tag the restaurant so a repost is possible. Food shots should be AI-generated from dish descriptions unless a restaurant has given permission to use their photos.

## SpoonScan (later)

Once Uncle Butter is established as an entertaining personality — not an advertisement — SpoonScan can enter his universe. One idea: he opens his refrigerator, scans the ingredients, and dramatically prepares whatever the app recommends.

## Episode backlog

| Episode | Comedy hook | Status |
| --- | --- | --- |
| Costco hot dog | Reviews a $1.50 warehouse hot dog like a revelation | Done — [episode 1](episodes/01-costco-hotdog/) |
| Taco Bell | Arrives dressed for fine dining | Planned |
| McDonald's fries | Examines them with a magnifying glass | Planned |
| Gas station sushi | Signs his last will before eating | Planned |
| Instant ramen | Presents it as a $300 tasting menu | Planned |
| Costco samples | Conducts an entire restaurant review | Planned |
| Airplane food | Brings his own silverware | Planned |
| Grocery shopping | Interviews vegetables | Planned |

## Repo layout

```
uncle-butter/
├── README.md
├── refs/                         # master character references
├── prompts/                      # reusable image, video, and voice prompts
├── voice/                        # locked Vincent voice sample
└── episodes/
    └── 01-costco-hotdog/         # final reel, scene still, and script
```
