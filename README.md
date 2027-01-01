# kintsugios-snapshots

Before every update KintsugiOS keeps the system as it is, and goes back to it on request.

It builds on [Timeshift](https://github.com/linuxmint/timeshift) and its Btrfs snapshots: Timeshift
makes them, lists them and deletes them. This package adds when they are made and a way back that fits
an encrypted disk and systemd-boot.

## Before an update

apt calls [`before-update`](data/before-update) before it changes packages, in the terminal as well as
from System Settings, which update through PackageKit. If something installed is updated or removed, a
service makes a snapshot. A new program alone is no reason for one.

- It takes about a second, and an update never fails because of it.
- The last three stay. Timeshift's own, daily and weekly, are not counted and not touched.
- A second update within ten minutes belongs to the first.
- With less than 2 GB of free space there is none.
- It is off when Timeshift's Btrfs mode is off.

## Going back

In System Settings under General > Software Update, or:

```sh
sudo kintsugios-snapshots list
sudo kintsugios-snapshots restore 2027-01-01_21-27-40      # takes effect at the next start
```

The old state is prepared beside the system and exchanged with it in one step. A power cut at any moment
leaves a computer that starts. What was there is a snapshot afterwards, so there is a way forward again. Until the restart the old system goes on running: what is
changed in it then, such as a password, is no longer taken along. System Settings restarts at once.

Files in `/home` are not part of it. These stay as they are today, too:

- people and their passwords: the disk is unlocked with today's password, so the account needs the same
- the keys of the encrypted disk. If the setting for unlocking it has changed since, the initramfs of the
  old state is made anew
- where partitions and the swapfile are, known networks, paired Bluetooth devices

The kernels of the old state are copied to the EFI partition by
[kintsugios-boot](https://github.com/kintsugios/boot). Snapshots that could not start are marked as not
usable and refused: those from before the disk was encrypted, or from the time of GRUB.

Timeshift's own "Restore" works as well: [a hook](data/restore-hooks.d/20-kintsugios-take-along) takes
along the same things.

### When the system no longer starts

Start RescueOS, or the stick, and choose **Utilities > Go Back to an Earlier State** in the menu bar.
Without the window, in the terminal:

```sh
sudo cryptsetup open /dev/nvme0n1p3 system                 # if it is encrypted
sudo kintsugios-snapshots --device /dev/mapper/system list
sudo kintsugios-snapshots --device /dev/mapper/system restore 2027-01-01_21-27-40
```

## A separate /boot

A system with `/boot` on a partition of its own, which its snapshots do not contain, gets a copy of `/boot`
into every snapshot ([`kintsugios-snapshot-boot`](data/kintsugios-snapshot-boot)). Timeshift's "Restore"
brings it back. `kintsugios-snapshots restore` does not support this layout.

## Build and test

```sh
tools/build-deb.sh          # into build/
python3 tests/units.py      # what needs no Btrfs
```

## License

BSD-3-Clause
