# Sleepless: an analog-horror week for Codename Engine

Boyfriend gets home late, puts on a long movie and tries to get some sleep.
The house has other plans. Noises echo down the hall, something answers from
the dark doorway, and at 3:33 AM he finds out who has been making them.

| Song | Time | Opponent | Where |
| --- | --- | --- | --- |
| **Late Feature** | 2:00 | The TV | Living room, 11:02 PM |
| **Can't Sleep** | 1:52 | A shadow in the doorway | Bedroom, 1:13 AM |
| **Reflection** | 2:24 | Boyfriend's distorted double | Hallway, 3:33 AM |

Easy, Normal and Hard charts for every song. Play it as the **SLEEPLESS** week in
Story Mode, or pick songs in Freeplay.

## What's in it

- **VHS look.** Every song runs through a tape shader (tracking jitter, rolling band,
  color bleed, scanlines, grain, vignette). A camcorder overlay shows `PLAY >` and a clock
  that keeps ticking through the night.
- **Story cards.** Each song opens on black with the time and a line of story. Reflection ends
  with a 6:00 AM card.
- **Noises.** Knocks, creaks, whispers and static are mixed into the songs with a long house
  echo. When one plays, the screen shakes, a caption appears (`[knocking]`), and Boyfriend
  flinches if he isn't singing.
- **Opponents.**
  - The TV has a face on its screen that sings, and it turns red for the last section.
    At the end of its song it clicks off.
  - The shadow (`images/characters/bf-shadow.png`) is an original character:
    hollow eyes leaking ink, a huge grin, a torn backwards cap, ripped clothes and a bat. It's barely there at first and gets
    clearer as the song goes on.
  - The double (`images/characters/bf-double.png`) is a grey, washed-out Boyfriend with
    blood-red hair and eyes, run through a shader that tears rows and adds constant jitter. His notes drain a little of your health on
    Normal and Hard, and short subliminal messages flash during his drops.
- **Beat effects.** Camera and HUD bumps get stronger as each song builds, with flashes and shakes
  when a drop hits. There are glitch bursts, and the lights cut out in the dark sections. The HUD
  sways during the finale.
- **Menus.** The title screen, main menu, Freeplay and Story Mode play like a tape:
  VHS shader, `PLAY >` and a running tape counter. There's a SLEEPLESS logo in FNF's bold
  menu font, the shadow and the TV on the title screen, new intro lines, a music-box menu
  theme, and the menu buttons and backgrounds redone in bone white and blood red.
- **Settings.** If shaders are turned off in the game's options, the scripts skip them.

## Install

Either way works:
- Put `Sleepless.zip` itself in Codename Engine's `mods` folder (the engine loads zipped
  mods), or
- right-click it, choose **Extract All**, and extract it to `mods/Sleepless`, so you have
  `mods/Sleepless/data/config/modpack.ini`, `mods/Sleepless/songs` and so on.

Then start the game, open the mods menu (TAB on the title screen) and choose **Sleepless**.
If an older copy is in `mods` (especially a `mods/Sleepless/Sleepless` folder), delete it first.

The player's Boyfriend is the one that ships with Codename Engine
(`assets/images/characters/bf.png`), so the mod has no copy of him. The shadow and the
double have their own sheets in the mod, made from his.

## Rebuild or change it

Needs Python 3 with `numpy`, `scipy`, `Pillow` and `playwright` (Chromium draws the
vector art in `shadowbf.py` and `rooms.py`), plus `ffmpeg` with Vorbis.

```bash
python3 fnf-mods/tools/sleepless/build.py
```

This rewrites `fnf-mods/Sleepless/` and `fnf-mods/Sleepless.zip`. On first run it clones
Codename Engine into `fnf-mods/.cache/` (for Boyfriend's sheet, the menu buttons and the
bold font). `build.py --menus` redoes only the menus, characters and scripts, and
`build.py --voices` redoes only the songs' vocals.

| File | What it controls |
| --- | --- |
| `tools/sleepless/songs.py` | Song structure, melodies, which sections are dark or glitchy, noises, story cards |
| `tools/sleepless/music.py` | Instruments, voices, sound effects, tape effects, chart generation |
| `tools/sleepless/scripts.py` | Shaders and the in-game HScript |
| `tools/sleepless/tv.py` | The TV character and its icons |
| `tools/sleepless/rooms.py` | The living room, bedroom and hallway |

The charts come from the same notes that sing the vocals, so every arrow lands on a sung note.

## FL Studio projects

`Sleepless-FL-Projects.zip` has a folder for each song with:

- **`<Song>.mid`**: every part as its own named track (both vocal lines, drums, bass, pad,
  drone, keys, arp, stabs, music box), with the tempo set and the song's sections saved as markers.
- **`stems/`**: Drums, Bass, Music, Noises and FX, and one stem per singer. Played together
  from bar 1 they are the finished song.
- **`README.txt`**: the steps below, the BPM, bar count and section list.

To open one in FL Studio:

1. Go to File > Import > MIDI file and pick the song's `.mid` with "Start new project" ticked.
   FL makes one channel per track at the right tempo.
2. Drag the stems onto the Playlist at bar 1.
3. Save. That's the `.flp`.

FL Studio's `.flp` format is closed, and no tool can reliably create one from scratch,
so the export is MIDI plus stems instead. FL opens both directly.

Rebuild the export with:

```bash
python3 fnf-mods/tools/sleepless/flexport.py
```

## Chromatics

`BF-Chromatic` and `Shadow-BF-Chromatic` are the two voices the songs are sung with,
made by `tools/sleepless/chromatic.py` and `voicebank.py`. They start from a real recorded
voice (the MBROLA "us2" diphone voice), re-sung at every pitch with the WORLD vocoder, at
48 kHz / 24-bit. BF has a smaller, brighter throat and a "b" on every note; Shadow BF has a
much deeper throat, a steady pitch and a whisper under it.

Building them needs `mbrola` and `mbrola-us2` (apt) and `pyworld` (pip). MBROLA voices can
be shared for free but not sold, so don't use these samples in anything that's sold.

- `*-Chromatic-Slicex.zip`: the whole chromatic in one WAV, which Slicex cuts up by itself.
  Every note goes up a semitone, and the vowel changes on each note in a repeating order
  (ee, aa, eye, eh, er, oo, oh, ah, ih, aw, uh, ay, ow, oy, then ee again).
- `*-Chromatic.zip`: every note of every vowel as its own FLAC (lossless), with `.sfz` maps
  for samplers.

## Mobile (official FNF app)

`Sleepless-Mobile.zip` is the same week ported to the official game's mod format
(V-Slice / Polymod, API 0.8.x), which the official FNF Mobile app on Android and iOS loads.
Unzip it and put the `Sleepless` folder in the game's `mods` folder; the README inside lists
where that is on each device. It has the same songs, charts, characters, rooms, VHS shaders,
story cards and scares. The menus stay the game's own.

Rebuild it with `python3 fnf-mods/tools/sleepless/vslice.py` (after `build.py`).
