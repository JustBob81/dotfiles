# Ubuntu Resolute live USB and XPS hardware check

Use this checklist before replacing Focal on the Dell XPS 13 9380. It boots
Ubuntu 26.04.1 Desktop from USB in **Try Ubuntu** mode. It is a compatibility
check, not an OS installation. Do not select Install Ubuntu or change the
internal drive.

The current Ubuntu Desktop image is `ubuntu-26.04.1-desktop-amd64.iso` (about
6.5 GB); the official Ubuntu guide requires an 8 GB or larger USB drive. A
128 GB drive is sufficient. Restoring the image erases all contents on the USB
and temporarily replaces its normal partition layout.

## Step 2: prepare the bootable USB

Run these commands on the existing laptop from a terminal. The VM replay
downloaded the ISO and Canonical-signed checksum files into this evidence
directory:

```sh
vm_dir="$HOME/.emacs.d/var/vm-desktop-resolute-20261205-190924"
cd "$vm_dir"

gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg \
  SHA256SUMS.gpg SHA256SUMS

awk '$2=="*ubuntu-26.04.1-desktop-amd64.iso"{print}' SHA256SUMS \
  | sha256sum --check
```

Require both `Good signature` and `ubuntu-26.04.1-desktop-amd64.iso: OK` before
using the image. If the evidence directory differs, locate the verified ISO and
its adjacent `SHA256SUMS` and `SHA256SUMS.gpg` files under
`~/.emacs.d/var/vm-desktop-resolute-*` and update `vm_dir` accordingly.

To write the USB:

1. Connect the USB and run `lsblk -dpno NAME,SIZE,MODEL,TRAN` to note its model
   and approximate size. The 128 GB device may display as about 119 GiB.
2. Open **Disks** (`gnome-disks`). Select that USB by model and capacity. Do not
   select the internal NVMe drive.
3. Open the drive menu (⋮), choose **Restore Disk Image…**, and select
   `ubuntu-26.04.1-desktop-amd64.iso` from `vm_dir`.
4. Recheck the target model/capacity in the confirmation dialog. Confirm the
   restore and wait for completion, then eject the USB.

This writes an image to the device; copying the ISO file onto it is not enough.
Do not use a raw `dd` command for this step. The restore destroys existing USB
contents. After the live test, reformat the drive if you want to use its full
capacity for regular file storage again.

## Step 3: boot and test the XPS

Connect the laptop to AC power, insert the prepared USB, power on, and press
**F12** when the Dell logo appears. Choose the USB/removable drive's UEFI entry.
At the Ubuntu start screen choose **Try Ubuntu**. Do not choose **Install
Ubuntu**. Do not open the installer or write to the internal drive.

Open a terminal in the live session. First confirm that it is the live system
and record its hardware/kernel details:

```sh
grep -E '^(PRETTY_NAME|VERSION_CODENAME)=' /etc/os-release
uname -r
cat /sys/class/dmi/id/product_name
cat /sys/class/dmi/id/bios_version
printf 'Session: %s\n' "${XDG_SESSION_TYPE:-unknown}"
lsblk -e7 -o NAME,TRAN,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL
findmnt /
```

`findmnt /` should show the live-session root, not the internal Ubuntu root as
the running system. Stop if the boot menu or any installer screen asks to erase
or repartition a disk.

### About commands in this checklist

The signed ISO's package manifest includes providers for common diagnostics
such as `nmcli`, `rfkill`, `ip`, `getent`, `bluetoothctl`, `lspci`, `libinput`,
`lsusb`, `wpctl`, `fwupdmgr`, and `journalctl`. The live session is not the full
installed profile, so still check command availability before using a tool.
`pactl` is from the separate `pulseaudio-utils` package, which is not listed in
the ISO manifest; `fprintd-list` is also not a required live-session command.
A missing command means **that diagnostic is unavailable**; it does not mean
the hardware failed. Use GNOME Settings/app-grid checks first, skip unavailable
CLI diagnostics, and record a check as deferred only when the behavior itself
could not be verified another way. Do not install packages in the live session
just to complete this checklist.

This availability inventory is informational:

```sh
run_optional() {
  local tool=$1
  shift
  if command -v "$tool" >/dev/null 2>&1; then
    "$tool" "$@"
  else
    printf 'SKIP: %s is not installed in this live session\n' "$tool"
  fi
}

for tool in nmcli rfkill ip getent bluetoothctl lspci libinput lsusb \
            wpctl pactl fprintd-list fwupdmgr journalctl; do
  if command -v "$tool" >/dev/null 2>&1; then
    printf 'available: %s (%s)\n' "$tool" "$(command -v "$tool")"
  else
    printf 'not installed; use the GUI fallback or defer: %s\n' "$tool"
  fi
done
```

### Connectivity and wireless

- [ ] Wi-Fi adapter appears and can connect to a trusted network.
- [ ] DNS and a basic HTTPS request work while connected.
- [ ] Bluetooth appears and can see/pair a device, if one is available.

```sh
run_optional nmcli device status
run_optional rfkill list
run_optional ip route
run_optional getent ahostsv4 archive.ubuntu.com
run_optional bluetoothctl show
```

The commands above are optional diagnostics. In particular, `bluetoothctl`
may be absent even when GNOME's Bluetooth panel is available. Use **Settings →
Wi-Fi** and **Settings → Bluetooth** to test connection and device discovery.
Open a trusted HTTPS site in Firefox to check end-to-end connectivity. Do not
record network names, addresses, or credentials in the repository.

### Graphics, display, and input

- [ ] Desktop renders without artifacts, freezes, or repeated display resets.
- [ ] Native resolution and a comfortable scaling setting are available.
- [ ] Brightness keys, keyboard, touchpad clicks, pointer movement, and gestures
  work.
- [ ] External display and dock work, if available; otherwise mark them deferred.

```sh
run_optional lspci -nnk
run_optional libinput list-devices
run_optional lsusb -t
```

Use **Settings → Displays** to inspect resolution, scaling, and external display
detection; use the keyboard brightness keys and touchpad directly. These user
visible checks are authoritative for this compatibility test. The optional
`lspci`, `libinput`, and `lsusb` commands only add diagnostic detail.

### Audio, microphone, camera, and fingerprint reader

- [ ] Speakers play the Settings test sound at a normal volume.
- [ ] Microphone input meter responds and a short recording is intelligible.
- [ ] Webcam opens and produces a stable image, if a camera app is available.
- [ ] Fingerprint reader is detected/usable if fingerprint login is required.

```sh
run_optional wpctl status
run_optional pactl list short sinks
run_optional pactl list short sources
ls -l /dev/video* 2>/dev/null || echo 'No video device node found'
run_optional lsusb
run_optional fprintd-list "$USER"
```

Use **Settings → Sound** for speaker and microphone tests. Search the app grid
for **Camera** or **Snapshot** to test the webcam. A listed USB device or
`/dev/video*` node confirms detection, but still open the camera app to verify
video. If the live image lacks a suitable camera app, mark the webcam check
deferred rather than installing software during this hardware check. `pactl`
and `fprintd-list` may not be installed on the live image; they are not
prerequisites. Also, fingerprint login may not be configured in a live session:
record whether the reader is detected if you can identify it, but do not treat
live-session enrollment as a required pass condition unless fingerprint login
is essential to your use.

### Suspend, resume, battery, and charging

- [ ] Suspend completes and the laptop resumes reliably at least once.
- [ ] Display, Wi-Fi, audio, keyboard, and touchpad recover after resume.
- [ ] Battery state/capacity and AC charging are reported.

Save no work in the live session, keep AC connected, then use the desktop power
menu's **Suspend** action. Wake the laptop and repeat the Wi-Fi/display checks.
If the system cannot resume, record it as a blocker; do not begin installation.

```sh
for p in /sys/class/power_supply/*; do
  [ -r "$p/type" ] || continue
  printf '\n%s (%s)\n' "$p" "$(cat "$p/type")"
  for attr in status capacity; do
    [ -r "$p/$attr" ] && printf '%s: %s\n' "$attr" "$(cat "$p/$attr")"
  done
done
```

### USB-C, dock, external devices, and firmware

- [ ] USB devices are detected; test USB-C ports with a dock/storage device if
  available.
- [ ] Dock Ethernet, audio, and external monitors work if those peripherals are
  available. Otherwise record each as deferred.
- [ ] Firmware devices are visible. Do not apply firmware updates from the live
  session as part of this check.

```sh
run_optional lsusb -t
run_optional fwupdmgr get-devices
run_optional journalctl -b -k -p err --no-pager
```

`fwupdmgr get-devices` is an optional inventory query. Do not run
`fwupdmgr update` here. If `fwupdmgr` is absent, defer firmware inventory until
after installation. Kernel error logs may include unrelated messages; note
only errors that match an observed device problem. If `journalctl` is absent,
skip this diagnostic rather than installing it.

## Record the result

Do not put Wi-Fi passwords, account tokens, the laptop serial/service tag, or
other secrets in GitHub. Record the outcome in a private note or copy this table
to a local file; this committed checklist stays generic.

| Check | Result (pass/fail/deferred) | Notes |
|---|---|---|
| USB boot and Try Ubuntu session | | |
| Wi-Fi and DNS | | |
| Graphics and display scaling | | |
| Keyboard, touchpad, brightness | | |
| Speakers and microphone | | |
| Webcam | | |
| Fingerprint reader | | |
| Suspend/resume | | |
| Battery and charging | | |
| USB-C, dock, external display | | |
| Firmware inventory | | |

When finished, shut down from the live session, remove the USB, and boot back
into Focal. Do not install Resolute until the live-boot, backup, and restore
gates in the [laptop installation runbook](ubuntu-resolute-laptop-install-runbook.md)
are all satisfied.
