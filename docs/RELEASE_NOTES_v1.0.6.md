# TEMPO-C v1.0.6

## Segmentation annotation

- **See the selected image’s annotation counts while editing.** The right panel shows counts by class for the selected image in both read-only preview and editing. The total for each image is also shown beside its filename in the shared list.
- **Check annotation totals across the loaded images.** The **Annotations on This Computer** footer shows class totals for the active shared pool or open local folder. In the shared pool, it includes annotations TEMPO-C keeps locally after submission, approval, or release. Hover over the heading for the scope of the totals. [Segmentation annotation workflow](GETTING_STARTED.md#your-first-shared-annotation)

## Stimulation setup

- **Install the pacing firmware on an unprogrammed Uno R4 Minima.** Setup can proceed after releasing the serial port when the board has never completed a TEMPO handshake. For a board that has completed the handshake, setup still requires successful shutdown of the connection before flashing.
- **Get more specific firmware setup messages.** Setup uses the sketch it compiled for the selected board and reports which step failed. A missing bootloader, USB permission failure, or verification failure after upload now has its own recovery instructions. [Install or update firmware](STIMULATION_SETUP.md#install-or-update-firmware)

## Windows installation

Download the installer for this version from the release page, verify its SHA-256 checksum, and close TEMPO-C before running setup. [Windows installation and recovery](GETTING_STARTED.md#install-on-windows)
