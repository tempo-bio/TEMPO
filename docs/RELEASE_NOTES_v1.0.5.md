# TEMPO-C v1.0.5

TEMPO is now **TEMPO-C**. Look for TEMPO-C in the Windows Start menu, on the desktop shortcut, and in the application. This release adds a calibration workflow for Focus Beta, expands Windows camera support, and keeps saved Hugging Face browser sign-ins connected across restarts.

## Camera acquisition and Focus Beta

- **Calibrate Focus Beta in Acquisition.** Capture planes at different depths or import original TIFFs, including multipage Z-stacks. In **Capture and Label**, mark sharp and blurred planes and assign whole fields to fitting or independent checking. In **Review Results**, inspect predictions on held-out fields before applying the profile. TEMPO-C selects the profile that matches the current camera settings, and you can restore the previous profile. Calibration requires multiple XY fields with sharp and blurred examples. You still adjust focus manually. [Focus calibration and recording quality](CAPTURE_QUALITY.md#calibrate-focus-beta)
- **Connect compatible Windows video inputs through DirectShow.** Autodetect lists available camera numbers in the background so you can connect a supported USB camera, HDMI capture adapter, or microscope camera with a compatible driver. TEMPO-C shows the resolution it receives. When the device reports a frame rate, TEMPO-C saves it and carries it forward when a native recording is recovered. Micro-Manager remains the route for motorized XY-stage control. [Camera setup](GETTING_STARTED.md#connect-a-camera) · [Recording recovery](CAPTURE_QUALITY.md#reanalysis-and-recovery)

## Stimulation

- **Use the corrected Uno R4 Minima pacing firmware from TEMPO-C.** Firmware v1.0.3 fixes numeric command parsing and serial acknowledgments, including synchronization replies. This addresses the rejected settings and acknowledgment timeouts documented for the firmware bundled with v1.0.4. Existing setups can install the corrected sketch through **Acquisition → Stimulation → Setup → Install / update firmware…**. [Firmware installation](STIMULATION_SETUP.md#install-or-update-firmware)
- **Install Stimulation Investigation 1 as a separate optional package.** Record experimental conditions and manual oscilloscope readings, attach instrument files, or collect raw A1/A2 ADC readings with the compatible development firmware. The toolkit preserves investigation JSON and attachments together and keeps the Stimulation panel available. Install the matching ZIP through **Settings → Application Tools → Optional Packages…**, then restart. [Stimulation Investigation guide](../stimulation_investigation_1/guide.md)

## Account and workspace

- **Stay signed in after closing TEMPO-C.** Browser sign-in renews automatically when the saved session needs it. TEMPO-C keeps the renewal credential in the operating system’s secure store. If an older installation prompts you to reconnect after upgrading, sign in through the browser and save the account once to enable renewal. [Account setup and credential storage](CREDENTIAL_SECURITY.md#browser-sign-in)
- **Hand off an existing workspace.** Updated guides show incoming maintainers how to check their own Hugging Face permissions, use their own Google account and Colab secrets, and verify the active dataset, models, shared settings, and notebook. [Workspace handoff](WORKSPACE_ADMINISTRATION.md#hand-off-workspace-responsibilities) · [Training workflow](TRAINING_WORKFLOW.md)

## Windows installation and upgrades

- **For a fresh installation**, download the Windows setup executable, verify its checksum, and follow Guided Setup. [Installation guide](GETTING_STARTED.md#install-on-windows)
- **From stable v1.0.4**, use **Settings → Application Tools → Check Software Updates**. TEMPO-C can download just the changes from a verified installation and fall back to the full package when needed. Startup now uses a separate read-only check for update availability. Update progress shows the current step, including recovery-file checks, package reconstruction, and preparation of the matching NVIDIA runtime for installations that use it. [Windows update and recovery](GETTING_STARTED.md#upgrade-tempo-c)
- **From a v1.0.5 prerelease**, download the stable v1.0.5 installer manually, close TEMPO-C, and run the installer. The updater offers only higher versions. [Windows installation and recovery](GETTING_STARTED.md#upgrade-tempo-c)
- **From a registered v1.0.0 or v1.0.1 Inno Setup installation**, the repair tool can prepare data migration when the original installer is unavailable. Prepare and verify the saved data before removing the old application. [Legacy Windows migration](WINDOWS_MIGRATION.md)
