# Yapfast StreamStretch

Experimental native Go Live video scaling patch for [Yapfast](https://github.com/yapfast/yapfast).

## Behavior

Incoming landscape screen shares narrower than 16:9 are stretched to the current player rectangle when it is wider than the video. This removes player-generated side bars without cropping the picture or changing the sender's video, network settings or Windows display resolution. Standard 16:9 streams, portrait shares and cameras retain their existing fit. To disable the behavior before launching the application, use the environment variable `YAPFAST_STRETCH_STREAMS=0`.

Native source is pinned to [Yapfast commit 852b09e567f7d2748afa9ebba7039df9b82da631](https://github.com/yapfast/yapfast/tree/852b09e567f7d2748afa9ebba7039df9b82da631). The patch is distributed under GPL-3.0-or-later, as is the upstream code. Build instructions use the upstream Windows cross-compile tooling. This is not an official Yapfast release; the source patch is included in this repository.

## Windows x64 build

The Actions workflow builds a separate portable Windows x64 ZIP, then runs the upstream smoke test on Windows. The source patch is verified against the pinned revision before compilation. Download the artifact from a successful GitHub Actions run. Close the original Yapfast before launching the portable version. For an isolated test without touching existing profile data, use `--data-dir` pointing to a new folder (you will need to sign in again).

A successful smoke test verifies startup only, not a live Discord screen share. The live rendering must still be checked in a call. Black bars baked into the transmitted pixels cannot be removed by this patch. Genuine landscape 4:3 and 16:10 streams may be stretched as well.
