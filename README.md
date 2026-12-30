# kintsugios-snapshots

Keeps the kernels in step with Timeshift's Btrfs snapshots.

An encrypted system has `/boot` on a partition of its own, which the snapshots of the system do not
contain. After going back to a snapshot, the kernels in `/boot` could lack their modules. So
[`kintsugios-snapshot-boot`](data/kintsugios-snapshot-boot) puts a copy of `/boot` into every snapshot
and restores it together with the snapshot. Timeshift calls it through `/etc/timeshift/backup-hooks.d`
and `restore-hooks.d`.

Without a separate `/boot`, or with rsync snapshots, the package does nothing.

Timeshift is not switched on here but by the installer of KintsugiOS.

## Build

```sh
tools/build-deb.sh          # into build/
```

## License

BSD-3-Clause
