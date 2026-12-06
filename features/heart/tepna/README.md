# The beat detector, copied from Tepna

The heart and strap lines start from heartbeat times. The fits took them from one ECG lead with the ECG engine
of the [Tepna suite](https://github.com/Plantucha/Tepna): a Pan-Tompkins detector on the lead band-passed
at 5 to 15 Hz, a refinement of each R peak to a fraction of a sample, and a signal quality index for each beat.

This folder holds the four files of Tepna that the loader needs for that, so that the heart tables can be
built from this repository alone. They are the files of Tepna commit
`413963da24d36899d4a916b4dfb16b7e7096f08a`, the version the fits and the scoring ran. Same author, same
licence (Apache-2.0).

| File here | Path in Tepna | SHA-256 of the file here | Against that commit |
|---|---|---|---|
| `clock.js` | `clock.js` | `9d099c77bd70d30d035ba1e9e1867399d5da5e50947cc72da8beb8433e15e498` | one name in one comment left out, see below |
| `kernel-constants.js` | `kernel-constants.js` | `0050ad3f9dc738121e9bccabbcc77cc95f5528f782f1a8978eada8ef436e2fa2` | unchanged |
| `ecgdex-dsp.js` | `ecgdex-dsp.js` | `77034f8fd477be7e781067f15254c89a98183a01548d0183b4451597505c2b87` | one clause of one comment left out, see below |
| `build-core.js` | `tools/build-core.js` | `9e9564c6a521fb2c36454fdb038e9bea41bdc360fec3b5b81fb0690d96b2d5c6` | unchanged |

**The two changes, both in comments.** In `ecgdex-dsp.js`, one clause of a comment named another project.
This copy has `[a clause that named another project is left out of this copy]` in its place. In `clock.js`,
one comment gave the name of a machine; this copy leaves the name out. No statement of the code is changed:
each of the two files differs from the commit in one comment line.

`ecgdex-dsp.js` is the whole ECG engine of Tepna, far more than the detector. The loader calls one function
of it, `ECGDSP.analyze`. `clock.js` and `kernel-constants.js` are loaded before it because it reads them.
`build-core.js` turns the three files into plain scripts.
[`../beats.excerpt.mjs`](../beats.excerpt.mjs) states the call, the scaling of the lead before it and the
rule for a usable beat. [`loader/build-cache.mjs`](../../../loader/build-cache.mjs) is the code that runs.

**Why this version and not the newest.** Tepna changed the engine after that commit. I built the heart table
of the 994 clinic nights with both versions and compared each with the table the scoring read.
With this version, 994 of 994 tables equal it in every cell. With the engine of Tepna commit
`0ede4e48f50106175e8513360870c76de5fdb083` (5 December 2026), 790 of 994 do and 204 do not: one later change
(Tepna commit `5a091d50e`) repairs a rejected heartbeat interval in another way. The beat times are the same
in both; the interval series is not. Every Tepna commit before that one gave the same table on the three
nights I tested.
A released model expects the beats of this version.

Do not edit these files here. A newer detector gives other beats, and so another input to the models.
