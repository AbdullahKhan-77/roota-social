# Background music

All tracks here are **CC0 1.0 (public domain)** from the FreePD archive (https://github.com/0lhi/FreePD,
mirror of freepd.com), so they can be used commercially on Instagram and LinkedIn with no credit needed.
Each file is a 60-second excerpt starting where the track settles in.

`tracks.json` says which post formats use which track; each video picks one of the matching tracks (rotating by post).

To add your own: drop a file here (mp3/wav/m4a) and add it to `tracks.json`. Good free sources:
- Pixabay Music: https://pixabay.com/music/ (commercial use, no attribution)
- Mixkit: https://mixkit.co/free-stock-music/ (Free License tracks only)
To try a track on an existing video: `python -m roota_social rescore queue/<folder> --music "assets/audio/music/<file>"`
