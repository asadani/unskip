# Unskip credits

## Traditional English proverbs

Unskip draws 75 traditional sayings from *A Dictionary of English Proverbs and Proverbial Phrases*, compiled by Thomas Preston.

The [Project Gutenberg edition](https://www.gutenberg.org/ebooks/39281) is the source for the wording and numbering. Each key in [unskip_proverbs.py](unskip_proverbs.py) matches the entry number in that edition. For example, entry 1525 is “Step by step the ladder is climbed.”

## Unskip messages

The other 425 messages draw on original writing for Unskip and the project's [resolution notes](docs/why-resolutions-fail.md). The [message catalog](unskip_messages.py) groups them by context. The ten review questions and [spinner phrases and tips](unskip_display.py) are separate from the 500 messages.

## Design and demo

The [wordmark](docs/media/unskip-wordmark.svg) and [icon](docs/media/unskip-logo.svg) are based on Anuj Sadani’s sketch combining a reversed K with the I in Unskip.

The [demo](docs/media/unskip-demo.mp4) uses Unskip output from a fictional plan. Its terminal scenes were drawn with Swift and AppKit using Menlo and Helvetica Neue. [FFmpeg](https://ffmpeg.org/) encoded the MP4 and GIF. The repository includes the rendered media only, without font files or encoder binaries.
